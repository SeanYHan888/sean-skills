"""Replay sanitized historical measurements with no SSH, scheduling, approvals or state writes.

One JSON object per line: job, step (completed marker), rows (optimizer rows
from step one), optionally status and sync. Each row needs optimizer_step,
training_loss and seconds_since_previous_optimizer_boundary. Only include
completed rows. Supply plan targets externally. Output contains aggregates.
"""
import argparse
from datetime import datetime
import json
from pathlib import Path
import statistics
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/remote-training-monitor/scripts"))
import progress
import slurm_waiter


def replay(run, total, save_every, baseline):
    rows = run["rows"]
    n = run["step"]
    if len(rows) != n or n > total or n < 1:
        raise ValueError("marker and trajectory disagree")
    periods = [r["seconds_since_previous_optimizer_boundary"] for r in rows]
    if any(not progress.finite(x) or x <= 0 for x in periods):
        raise ValueError("invalid timing")
    # The rolling health rule uses past information only. The retrospective
    # comparison additionally uses a fixed full-trace baseline for both methods.
    fixed = statistics.median(periods)
    online = baseline or (statistics.median(periods[:50]) if n >= 50 else None)
    mean_alerts = median_alerts = online_alerts = windows = 0
    for i in range(1, n + 1):
        sample = rows[:i]
        report = progress.diagnose(sample, i, total, age=0, baseline=online if i > 50 else None,
                                   save_every=save_every)
        if report["health"] == "STALLED" or (i < total and report["health"] == "UNKNOWN"):
            raise ValueError(f"step {i}: {report['reason']}")
        if i == total and report["reason"] != "verify final checkpoint and completion":
            raise ValueError("missing finalization check")
        if i > 50 and i < total:
            online_alerts += report["health"] == "SLOW"
        if i >= 50:
            window = periods[i-50:i]
            windows += 1
            mean_alerts += statistics.mean(window) > fixed / 0.8
            median_alerts += statistics.median(window) > fixed / 0.8
    sync = run.get("sync") or {}
    return dict(job=run["job"], completed=n, median_s=round(fixed, 3),
                post_save_s=[round(v, 2) for v in periods[save_every::save_every]],
                retrospective_windows=windows, mean_flags=mean_alerts, median_flags=median_alerts,
                online_windows=max(0, min(n, total - 1) - 50), online_flags=online_alerts,
                original_sync_issues=[k for k, v in sync.items() if v != "verified"],
                observed_stage=run.get("status"), last_signal=report["reason"])


def replay_polls(source):
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "changes"
        log = slurm_waiter.PollLog(path)
        for line in source.read_text().splitlines():
            timestamp, *fields = line.split()
            now = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
            if fields == ["lookup", "failed"]:
                if not log.polls:
                    raise ValueError("first poll has no job identities")
                read = None
            else:
                data = dict(pair.split("=", 1) for pair in fields)
                jobs = [dict(key=k, job=k) for k in data]
                read = ({k: (v, "", "") for k, v in data.items()}, {})
            log.record(jobs, read, now)
        return dict(polls=log.polls, changes=len(path.read_text().splitlines()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("history", type=Path)
    parser.add_argument("--total", required=True, type=int)
    parser.add_argument("--save-every", required=True, type=int)
    parser.add_argument("--baseline", type=float)
    parser.add_argument("--poll-log", type=Path)
    args = parser.parse_args()
    with args.history.open() as stream:
        result = [replay(json.loads(line), args.total, args.save_every, args.baseline) for line in stream]
    print(json.dumps(dict(runs=result, poll_log=replay_polls(args.poll_log) if args.poll_log else None),
                     indent=2, allow_nan=False))
