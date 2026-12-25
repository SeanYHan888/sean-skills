import runpy
import unittest
from pathlib import Path

verify = runpy.run_path(str(Path(__file__).resolve().parents[1] /
                       "skills/remote-job-preflight/scripts/check_receipt.py"))["verify"]


class ReceiptTest(unittest.TestCase):
    def test_fresh_and_bound(self):
        packet = "a" * 64
        receipt = dict(pipeline="offline-v1", status="PASS", packet_sha256=packet, run="r",
                       content="b" * 64, fingerprint="c" * 64, checked_at=999)
        verify(receipt, packet, "r", 1000)
        for change in [dict(run="s"), dict(packet_sha256="d" * 64), dict(checked_at=1001),
                       dict(checked_at=699), dict(status="READY"), dict(fingerprint=None),
                       dict(content=""), dict(pipeline="legacy")]:
            with self.subTest(change=change), self.assertRaises(ValueError):
                verify({**receipt, **change}, packet, "r", 1000)


class WaiterTest(unittest.TestCase):
    def test_marker_only_wakes_opted_in_job(self):
        w = runpy.run_path(str(Path(__file__).resolve().parents[1] /
                           "skills/remote-training-monitor/scripts/slurm_waiter.py"))
        spec = "key=r,job=42,stage=run,deadline=2030-01-01T00:00:00Z"
        jobs = [w["parse_job"](spec + ",first_step=/scratch/run/marker")]
        now = w["parse_time"]("2029-01-01T00:00:00Z")
        def poll(ages):
            return w["events_for"](jobs, ({"42": ("RUNNING", "", "")}, ages), now, now, {})
        self.assertFalse(poll({}))
        self.assertIn("verify optimizer", poll({"r": 0})[0][2])
        jobs[0] = w["parse_job"](spec)
        self.assertFalse(poll({"r": 0}))
        with self.assertRaises(ValueError):
            w["parse_job"](spec + ",first_step=relative")
