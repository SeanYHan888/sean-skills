"""Regression tests using synthetic scheduler replies and temporary writer state."""
import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from test_validate_state import state
from test_slurm_waiter import TOOL_STUB

S = Path(__file__).resolve().parents[1] / "skills/remote-training-monitor/scripts"
sys.path.insert(0, str(S))
import board
import checklist
import progress
import slurm_waiter as waiter


def rows(n):
    return [dict(optimizer_step=i, training_loss=0.5,
                 seconds_since_previous_optimizer_boundary=140 if i == 101 else 9)
            for i in range(1, n + 1)]


class Progress(unittest.TestCase):
    def test_speed_and_eta(self):
        obs = progress.diagnose(rows(125), 125, 477, age=1, baseline=9, save_every=100)
        self.assertEqual(obs["health"], "FINE")
        self.assertEqual(obs["remaining_to_last_step_s"], 9 * 352 + 131 * 3 - 1)
        self.assertEqual(progress.diagnose(rows(100), 100, 477, age=10, baseline=6)["health"], "SLOW")

    def test_phase_and_timeouts(self):
        for phase in ("saving", "finalizing", "archiving"):
            self.assertEqual(progress.diagnose(rows(10), 10, 20, phase=phase, age=9999,
                                               confirmed=True)["health"], "UNKNOWN")
        self.assertEqual(progress.diagnose(rows(2), 2, 2, age=5000, confirmed=True)["health"], "UNKNOWN")
        for step in (0, 1):
            for verified, expected in [(False, "UNKNOWN"), (True, "STALLED")]:
                self.assertEqual(progress.diagnose(rows(step), step, 3, age=900, startup_age=900,
                                                   confirmed=verified)["health"], expected)
        bad = rows(2)
        bad[1]["training_loss"] = float("inf")
        self.assertEqual(progress.diagnose(bad, 2, 2, age=1)["health"], "STALLED")
        self.assertEqual(progress.diagnose(rows(1), 2, 3, age=1)["health"], "UNKNOWN")

    def test_waiter_reconciliation(self):
        now = datetime.now(timezone.utc)
        later = now + waiter.timedelta(hours=2)
        def poll(stage, status, reason="None"):
            job = dict(key="x", job="1", stage=stage, status_file="marker", stall=600, deadline=later)
            return waiter.events_for([job], ({"1": (status, reason, "")}, {"x": 900}), now, later, {})
        self.assertFalse(poll("queue", "PENDING", "Dependency"))
        self.assertEqual(poll("queue", "PENDING", "DependencyNeverSatisfied")[0][0], 6)
        self.assertEqual(poll("run", "PENDING")[0][0], 6)
        self.assertFalse(poll("run", "SUSPENDED"))
        self.assertFalse(poll("run", "COMPLETING"))
        self.assertEqual(poll("run", "RUNNING")[0][0], 5)

    def test_board_counts(self):
        now = datetime.now(timezone.utc)
        for lifecycle, expected in (("APPROVED", "Approved"), ("CANCELLED", "Cancelled"), ("FAILED", "Failed")):
            self.assertEqual(board.lane_for(dict(run_state=lifecycle), now), expected)

    def test_log_and_checks(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "poll"
            log = waiter.PollLog(path)
            for status in ("PENDING", "PENDING", "", "PENDING"):
                log.record([dict(key="x", job="1")], ({"1": (status, "", "")}, {}), datetime.now(timezone.utc))
            self.assertEqual(len(path.read_text().splitlines()), 3)
            self.assertEqual(json.loads(path.with_suffix(".latest").read_text())["polls"], 4)
            doc = Path(tmp) / "packet"
            doc.write_text('{"checks":["one","two"]}')
            digest = hashlib.sha256(doc.read_bytes()).hexdigest()
            self.assertEqual(checklist.expand(doc, digest, "checks"), {"1": "one", "2": "two"})
            doc.write_text('{"checks":["one"]}')
            with self.assertRaises(ValueError):
                checklist.expand(doc, digest, "checks")


class Journal(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.base = Path(folder.name).resolve()
        self.root = self.base / ".remote-monitor"
        self.env = dict(os.environ, FAKE_DIR=str(self.base), PATH=str(self.base) + ":" + os.environ["PATH"])
        self.env["MONITOR_TOKEN"] = self.ctl("claim", "writer")
        stub = self.base / "squeue"
        stub.write_text(TOOL_STUB.replace("#!/bin/sh", "#!/bin/sh\n[ -z \"$MONITOR_TOKEN\" ] || exit 1"))
        stub.chmod(0o755)
        for key in ("1", "2"):
            (self.base / ("squeue_" + key)).write_text(key + "|FAILED|None|Unknown\n")
            folder = self.root / key
            folder.mkdir()
            (folder / "plan.md").write_text("---\ncoordination: writer-v1\n---\n")
            sample = state(covers=["1", "2"])
            sample["cursor"]["wake_id"] = "w1"
            sample["current_attempt"]["job_id"] = key
            sample["target_key"] = key
            self.ctl("save", key, "new", data=json.dumps(sample))

    def ctl(self, *args, ok=True, data=None):
        result = subprocess.run([sys.executable, str(S / "controller.py"), str(self.base), *args],
                                input=data, env=self.env, capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode == 0, ok, result.stderr)
        return result.stdout.strip()

    def observe(self, key):
        path = self.root / key / "state.json"
        doc = json.loads(path.read_text())
        doc["last_observed"] = datetime.now(timezone.utc).isoformat()
        doc["cursor"]["observed_wake"] = "w1"
        doc.update(run_state="FAILED", monitor=dict(state="OFF", reason="needs-decision"))
        self.ctl("save", key, hashlib.sha256(path.read_bytes()).hexdigest(), data=json.dumps(doc))

    def test_shared_waiter_partial_handling_and_handoff(self):
        proc = subprocess.run([sys.executable, str(S / "slurm_waiter.py"), "--host", "local",
                               "--project", str(self.base), "--wake", "w1",
                               "key=1,job=1,stage=queue", "key=2,job=2,stage=queue"],
                              env=self.env, capture_output=True, text=True, timeout=10)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        def pending():
            return [r["key"] for r in board.collect(self.base, 7)["Unacknowledged wakes"]]
        self.assertEqual(pending(), ["1", "2"])
        self.assertEqual(board.collect(self.base, 7)["Queued"][0]["monitor"], "waiter exited")
        self.ctl("ack", "w1", "1", ok=False)
        self.observe("1")
        self.ctl("ack", "w1", "1")
        self.ctl("ack", "w1", "1", ok=False)
        self.assertEqual(pending(), ["2"])
        self.ctl("handoff", "next")
        new = self.ctl("claim", "next")
        self.ctl("ack", "w1", "2", ok=False)
        self.env["MONITOR_TOKEN"] = new
        self.observe("2")
        self.ctl("ack", "w1", "2")
        self.assertEqual(pending(), [])


class Coverage(unittest.TestCase):
    def test_matching_packet_and_job_required_for_coverage(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            sample = state()
            folder = base / ".remote-monitor" / sample["target_key"]
            folder.mkdir(parents=True)
            sample["cursor"]["packet_sha256"] = "a" * 64
            (folder / "state.json").write_text(json.dumps(sample))
            path = base / "evidence/docs/packet/receipts/submissions.json"
            path.parent.mkdir(parents=True)
            job = sample["current_attempt"]["job_id"]
            ticket = dict(run="r", job=job, packet_sha256="b" * 64)
            doc = dict(captured_at_utc="2026-11-09T01:02:03Z",
                       accounting_utc={job: dict(JobID=job, State="PENDING")},
                       receipts={"r": {"train.json": ticket}})
            path.write_text(json.dumps(doc))
            self.assertEqual(len(board.collect(base, 7)["Unmonitored submissions"]), 1)
            ticket["packet_sha256"] = "a" * 64
            path.write_text(json.dumps(doc))
            self.assertFalse(board.collect(base, 7)["Unmonitored submissions"])

    def test_sustained_slowdown_and_missing_evidence(self):
        data = rows(125)
        for row in data[-30:]:
            row["seconds_since_previous_optimizer_boundary"] = 18
        self.assertEqual(progress.diagnose(data, 125, 477, age=0, baseline=9)["health"], "SLOW")
        self.assertEqual(progress.diagnose(data, 125, 477, baseline=9)["health"], "UNKNOWN")
        data[-1].pop("seconds_since_previous_optimizer_boundary")
        self.assertEqual(progress.diagnose(data, 125, 477, age=0, baseline=9)["health"], "UNKNOWN")
