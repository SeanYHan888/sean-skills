#!/usr/bin/env python3
"""Render the run board from every .remote-monitor/*/state.json in a project.

Standard library only. Reads each state file, groups the runs into lanes and
prints Markdown (default) or JSON. A state file that fails validation is listed
in its own lane rather than dropped, so a broken monitor stays visible.

Usage:
    board.py [<project-dir>] [--days 7] [--json]

Add --receipts FILE for other cached submission snapshots. No scheduler calls.
"""

import argparse
import subprocess
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import validate_state  # noqa: E402

from controller import project_root  # noqa: E402

LANES = [
    "Unacknowledged wakes",
    "Unmonitored submissions",
    "Delivery incomplete",
    "Approved",
    "Needs your decision",
    "Running",
    "Queued",
    "Planned",
    "Done",
    "Failed",
    "Cancelled",
    "Invalid state files",
]


def parse_time(value):
    if not value:
        return None
    try:
        moment = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return moment if moment.tzinfo else moment.replace(tzinfo=timezone.utc)
    except (ValueError, AttributeError, TypeError):
        return None


def lane_for(state, cutoff):
    monitor = state.get("monitor") or {}
    if monitor.get("state") == "WAITING" or (
        monitor.get("state") == "OFF" and monitor.get("reason") == "needs-decision"
    ):
        return "Needs your decision"
    run_state = state.get("run_state")
    if run_state == "RUNNING":
        return "Running"
    if (state.get("cursor") or {}).get("delivery") in ("partial", "failed", "pending") and run_state in ("PASSED", "FAILED"):
        return "Delivery incomplete"
    if run_state == "APPROVED":
        return "Approved"
    if run_state == "QUEUED":
        return "Queued"
    if run_state == "PLANNED":
        return "Planned"
    since = parse_time(state.get("since")) or parse_time(state.get("last_observed"))
    if since is not None and since < cutoff:
        return None
    if run_state == "PASSED":
        return "Done"
    if run_state in ("FAILED", "CANCELLED"):
        return "Failed" if run_state == "FAILED" else "Cancelled"
    return None


def monitor_text(state):
    monitor = state.get("monitor") or {}
    hb = state.get("heartbeat") or {}
    kind = monitor.get("state", "?")
    if kind == "WATCHING":
        if hb.get("mode") == "completion":
            shared = f" · one waiter for {len(hb['covers'])} runs" if len(hb.get("covers") or []) > 1 else ""
            return f"watching · wakes on exit, backstop {hb.get('deadline') or '—'}{shared}"
        return f"watching · every {hb.get('interval_min', '?')} min"
    if kind == "WAITING":
        return f"waiting on you: {monitor.get('reason') or '—'}"
    if kind == "RECOVERING":
        return "recovering"
    return f"off ({monitor.get('reason') or '—'})"


def job_text(state):
    attempt = state.get("current_attempt") or {}
    plane = attempt.get("control_plane")
    job = attempt.get("job_id")
    if not job:
        return "—"
    return f"{plane} {job}" if plane else str(job)


def progress_text(state):
    p = state.get("progress") or {}
    parts = []
    delivery = state.get("cursor", {}).get("delivery")
    if delivery in ("pending", "partial", "failed", "recovered", "verified"):
        parts.append("delivery " + delivery)
    if p.get("step") is not None and p.get("total_steps"):
        parts.append(f"{p['step']}/{p['total_steps']}")
    elif p.get("stage"):
        parts.append(p["stage"])
    if p.get("eta"):
        parts.append(f"ETA {p['eta']}")
    checks = state.get("checks") or {}
    if state.get("run_state") in ("PASSED", "FAILED") and checks.get("total"):
        parts.append(f"checks {checks.get('passed', 0)}/{checks['total']}")
    return " · ".join(parts) or "—"


def sources(project, extra):
    roots = {project}
    if (project / ".git").is_dir():
        output = subprocess.check_output(["git", "-C", str(project), "worktree", "list", "--porcelain", "-z"],
                                         text=True, timeout=10)
        for field in output.split("\0"):
            if field.startswith("worktree "):
                candidate = Path(field[9:])
                if (candidate / ".git").is_file() and project_root(candidate) == project:
                    roots.add(candidate)
    return sorted(set(map(Path, extra)) | {
        path for base in roots for path in base.glob("evidence/docs/*/receipts/submissions.json")
    })


def add_receipts(rows, files, covered):
    latest = {}
    for path in files:
        try:
            data = json.loads(path.read_text())
            captured = data["captured_at_utc"]
            when = parse_time(captured)
            if when is None:
                raise ValueError("invalid receipt time")
            for run, bundle in data["receipts"].items():
                for kind in ("prepare", "train", "archive", "recover"):
                    item = bundle.get(kind + ".json")
                    if item is None:
                        continue
                    job = item["job"]
                    account = data["accounting_utc"][job]
                    if (item["run"] != run.removesuffix(".recovery") or account["JobID"] != job
                            or not item.get("packet_sha256")):
                        raise ValueError("submission identity mismatch")
                    identity = (job, item["packet_sha256"], run)
                    if identity not in latest or when > latest[identity][0]:
                        latest[identity] = (when, captured, account["State"], kind)
        except (OSError, ValueError, KeyError, AttributeError, TypeError) as error:
            rows["Invalid state files"].append(dict(key=str(path), problem=str(error)))
    for (job, packet, run), (_, observed, status, kind) in latest.items():
        if status not in ("PENDING", "RUNNING", "CONFIGURING", "COMPLETING", "SUSPENDED", "REQUEUED"):
            continue
        if (job, packet) in covered:
            continue
        rows["Unmonitored submissions"].append(dict(
            key=run, run=run, job="slurm " + job, state="cached " + status, health="—",
            since="—", observed=observed, progress=kind, monitor="coverage unconfirmed",
            next="verify scheduler and packet " + packet[:10]))


def collect(project_dir, days, receipts=()):
    project = project_root(project_dir)
    root = project / ".remote-monitor"
    covered = set()
    spent = set()
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    rows = {lane: [] for lane in LANES}
    schema = json.loads((Path(__file__).resolve().parent.parent / "state.schema.json").read_text())
    for path in sorted((root / ".control").glob("wake-*.json")):
        try:
            wake = json.loads(path.read_text())
            for key, entry in wake["entries"].items():
                spent.add((key, wake["wake"]))
                if not entry.get("handled_at"):
                    rows["Unacknowledged wakes"].append(dict(
                        key=key, run=key, job="slurm " + entry["job"], state="recheck",
                        health="—", since=wake["detected_at"], observed="—",
                        progress="events " + str(entry["codes"]), monitor="waiter exited",
                        next="reconcile " + wake["wake"]))
        except (ValueError, KeyError, TypeError, AttributeError, OSError) as error:
            rows["Invalid state files"].append(dict(key=str(path), problem=str(error)))
    for state_path in sorted(root.glob("*/state.json")):
        try:
            state = json.loads(state_path.read_text())
        except (OSError, json.JSONDecodeError) as exc:
            rows["Invalid state files"].append({"key": state_path.parent.name, "problem": f"not JSON: {exc}"})
            continue
        errors = []
        validate_state.check(state, schema, "state", errors)
        if not errors:
            validate_state.semantic(state, errors)
        if not errors and state["target_key"] != state_path.parent.name:
            errors.append("state key does not match directory")
        if errors:
            rows["Invalid state files"].append({"key": state_path.parent.name, "problem": "; ".join(errors[:3])})
            continue
        cursor = state["cursor"]
        exhausted = (state["target_key"], str(cursor.get("wake_id"))) in spent
        if state["monitor"]["state"] == "WATCHING" and not exhausted:
            attempt = state["current_attempt"] or {}
            if attempt.get("control_plane") == "slurm":
                covered.add((attempt.get("job_id"), str(cursor.get("packet_sha256"))))
        lane = lane_for(state, cutoff)
        if lane is None:
            continue
        rows[lane].append(
            {
                "key": state["target_key"],
                "run": state["run_name"],
                "job": job_text(state),
                "state": state["run_state"],
                "health": state.get("health") or "—",
                "since": state.get("since") or "—",
                "progress": progress_text(state),
                "observed": state.get("last_observed") or "—",
                "monitor": "waiter exited" if exhausted and state["monitor"]["state"] == "WATCHING" else monitor_text(state),
                "next": state.get("next_action", "—"),
            }
        )
    try:
        files = sources(project, receipts)
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        rows["Invalid state files"].append(dict(key="worktrees", problem=str(error)))
        files = list(map(Path, receipts))
    add_receipts(rows, files, covered)
    for lane in LANES:
        rows[lane].sort(key=lambda r: r.get("since", ""), reverse=True)
    return rows


def render_markdown(rows, project_dir, days):
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%MZ")
    needs = len(rows["Needs your decision"])
    out = [f"# Run board · {Path(project_dir).name} · {now}", ""]
    out.append(
        f"Needs you: {needs} · running: {len(rows['Running'])} · queued: {len(rows['Queued'])} · "
        f"planned: {len(rows['Planned'])} · done ({days} d): {len(rows['Done'])} · "
        f"failed ({days} d): {len(rows['Failed'])} · cancelled: {len(rows['Cancelled'])} · "
        f"approved: {len(rows['Approved'])} · unhandled: {len(rows['Unacknowledged wakes'])} · "
        f"coverage unconfirmed: {len(rows['Unmonitored submissions'])} · "
        f"delivery incomplete: {len(rows['Delivery incomplete'])}"
    )
    out.append(
        "Local cache and submission snapshots only. No live scheduler lookup."
    )
    out.append("")
    for lane in LANES:
        items = rows[lane]
        if not items:
            continue
        out.append(f"## {lane}")
        out.append("")
        if lane == "Invalid state files":
            out.append("| Key | Problem |")
            out.append("| --- | --- |")
            for r in items:
                out.append(f"| {r['key']} | {r['problem']} |")
        else:
            out.append("| Run | Job | State | Health | Since | Observed | Progress | Monitor | Next |")
            out.append("| --- | --- | --- | --- | --- | --- | --- | --- | --- |")
            for r in items:
                out.append(
                    f"| {r['run']} | {r['job']} | {r['state']} | {r['health']} | {r['since']} | {r['observed']} | "
                    f"{r['progress']} | {r['monitor']} | {r['next']} |"
                )
        out.append("")
    if sum(len(v) for v in rows.values()) == 0:
        out.append("No monitors under .remote-monitor/.")
    return "\n".join(out).rstrip() + "\n"


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", nargs="?", default=".")
    parser.add_argument("--days", type=int, default=7)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--receipts", action="append", default=[])
    args = parser.parse_args(argv[1:])
    project = project_root(args.project)
    rows = collect(project, args.days, args.receipts)
    if args.json:
        print(json.dumps(rows, indent=2))
    else:
        sys.stdout.write(render_markdown(rows, project, args.days))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
