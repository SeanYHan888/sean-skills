"""Offline regressions for the removable Codex Slurm fallback."""
import copy
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from test_validate_state import state

CODEX = Path(__file__).resolve().parents[1] / "skills/remote-training-monitor/harnesses/codex"
sys.path.insert(0, str(CODEX))
import batch

NOW = datetime(2026, 1, 1, 1, tzinfo=timezone.utc)
SUBMIT = "2026-01-01T00:00:00"


def graph(first=1, host="cluster"):
    nodes = [dict(job=str(first), name="a", role="train", submit=SUBMIT, when=None, parents=[]),
             dict(job=str(first + 1), name="b", role="archive", submit=SUBMIT,
                  when="afterany", parents=[str(first)])]
    return dict(nodes=nodes, host=host, account="project", user="operator", packet="a"*64,
                thread="thread", generation=1, revision=1, attempt="phase-1-attempt-1")


def row(job, status, reason="None"):
    code = "1:0" if status == "FAILED" else "0:0"
    name = "a" if int(job) % 2 else "b"
    end = "2026-01-01T00:30:00" if status in batch.FINAL else "Unknown"
    return f"{job}|{name}|project|operator|{status}|{code}|{SUBMIT}|Unknown|{end}|{reason}\n"


def member(g):
    return dict(graph=g, last=SUBMIT+"Z", interval=10, digest="x")


class Tick(unittest.TestCase):
    def test_shared_reads_and_late_tick(self):
        groups = {"a": member(graph()), "b": member(graph(3))}
        records = batch.parse_rows(row(1, "FAILED")+row(2, "RUNNING")+row(3, "COMPLETED")+row(4, "COMPLETED"))
        with patch.object(batch, "lookup", return_value=records) as read:
            result = batch.tick(groups, NOW, read)
            read.assert_called_once_with("cluster", {"1", "2", "3", "4"})
        a, b = result["members"].values()
        self.assertEqual(a["outstanding"], ["2"])
        self.assertEqual(a["nodes"]["1"]["action"], "inspect_failure")
        self.assertEqual(b["verify"], ["3", "4"])
        self.assertTrue(b["overdue"])
        self.assertFalse(result["no_active_members"])
        groups["b"]["graph"]["handled"] = b["nodes"]
        again = batch.tick(groups, NOW, lambda *_: records)
        self.assertEqual(again["members"]["b"]["changed"], [])
        self.assertEqual(again["members"]["a"]["changed"], ["1", "2"])

    def test_archival_does_not_prove_training_pass(self):
        data = batch.parse_rows(row(1, "FAILED") + row(2, "COMPLETED"))
        g = graph()
        self.assertEqual(batch.reconcile(g, data)["1"]["action"], "inspect_failure")
        self.assertEqual(batch.reconcile(g, data)["2"]["action"], "verify_outputs")
        g["nodes"][1]["when"] = "afterok"
        self.assertEqual(batch.reconcile(g, data)["2"]["action"], "reconcile")
        g["nodes"][1]["when"] = "afternotok"
        self.assertEqual(batch.reconcile(g, data)["2"]["action"], "verify_outputs")

    def test_missing_duplicate_mismatched_and_cancelled(self):
        for line in ("", row(1, "FAILED")*2, row(1, "FAILED").replace("operator", "other")):
            result = batch.reconcile(graph(), batch.parse_rows(line))
            self.assertEqual(result["1"]["action"], "reconcile")
        data = batch.parse_rows(row(1, "CANCELLED")+row(2, "PENDING", "DependencyNeverSatisfied"))
        self.assertEqual(batch.reconcile(graph(), data)["1"]["action"], "verify_stop")
        self.assertEqual(batch.reconcile(graph(), data)["2"]["action"], "blocked")

    def test_invalid_graph_and_overlapping_jobs(self):
        for field, value in [("parents", ["2"]), ("job", "1"), ("when", "after")]:
            g = graph()
            g["nodes"][1][field] = value
            with self.assertRaises(ValueError):
                batch.validate_graph(g)
        with self.assertRaises(ValueError):
            batch.tick({"a": member(graph()), "b": member(graph())}, NOW, None)

    def test_failed_host_does_not_hide_healthy_peer(self):
        def read(host, jobs):
            if host == "unavailable":
                raise OSError()
            return batch.parse_rows(row(1, "RUNNING")+row(2, "PENDING"))
        groups = {"a": member(graph()), "b": member(graph(host="unavailable"))}
        groups["a"]["graph"]["requested_min"] = 5
        result = batch.tick(groups, NOW, read)
        self.assertEqual(result["suggested_minutes"], 5)
        self.assertEqual(result["members"]["a"]["nodes"]["1"]["action"], "check_progress")
        self.assertEqual(result["members"]["b"]["nodes"]["1"]["action"], "reconcile")
        self.assertFalse(result["no_active_members"])

    def test_query_is_read_only_and_does_not_forward_writer_token(self):
        with patch.dict(batch.os.environ, MONITOR_TOKEN="private"), patch.object(batch.subprocess, "run") as run:
            run.return_value.stdout = row(1, "RUNNING")
            batch.lookup("cluster", {"1", "2"})
            cmd = run.call_args.args[0]
            self.assertIn("sacct -X -n -P -j 1,2", cmd[-1])
            self.assertNotIn("MONITOR_TOKEN", run.call_args.kwargs["env"])
            self.assertEqual(run.call_count, 1)
            with self.assertRaises(ValueError):
                batch.lookup("-bad", {"1"})


class Membership(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.project = Path(tmp.name).resolve()
        self.root = self.project/".remote-monitor"
        control = self.root/".control"
        control.mkdir(parents=True)
        (control/"writer.json").write_text(json.dumps(dict(generation=1, owner="session", pending=None)))
        self.sample = state(harness="codex", mode="interval", id="timer", interval_min=10,
                            project_dir=str(self.project))
        for key, start in (("a", 1), ("b", 3)):
            d = self.root/key
            d.mkdir()
            (d/"plan.md").write_text("---\ncoordination: writer-v1\n---\n")
            doc = copy.deepcopy(self.sample)
            doc["target_key"] = key
            doc["current_attempt"]["job_id"] = str(start)
            doc["cursor"].update(codex=graph(start), packet_sha256="a"*64)
            (d/"state.json").write_text(json.dumps(doc))

    def stop(self, key):
        path = self.root/key/"state.json"
        doc = json.loads(path.read_text())
        doc.update(heartbeat=None, monitor=dict(state="OFF", reason="stopped"))
        path.write_text(json.dumps(doc))

    def test_detach_does_not_pause_group(self):
        args = self.project, ["a", "b"], "timer", "thread", 1
        self.stop("a")
        active, inactive = batch.members(*args)
        self.assertEqual(list(active), ["b"])
        self.assertEqual(inactive, ["a"])
        self.stop("b")
        self.assertTrue(batch.tick(batch.members(*args)[0], NOW, None)["no_active_members"])

    def test_stale_or_incomplete_membership(self):
        for keys, timer, thread, gen in [(["a"], "timer", "thread", 1),
                                          (["a", "b"], "timer", "thread", 2),
                                          (["a", "b"], "timer", "elsewhere", 1),
                                          (["a", "b"], "stale", "thread", 1)]:
            with self.assertRaises(ValueError):
                batch.members(self.project, keys, timer, thread, gen)


class History(unittest.TestCase):
    def test_short_failure_and_child_between_ticks(self):
        from replay import replay
        records = batch.parse_rows(row(1, "FAILED")+row(2, "COMPLETED"))
        records["1"].update(start="2026-01-01T00:00:20", end="2026-01-01T00:00:38")
        records["2"].update(start="2026-01-01T00:00:40", end="2026-01-01T00:01:10")
        g = graph()
        g["startup_limit_s"] = 900
        report = replay({"key": g}, records)
        self.assertEqual(report["shared_reads"], 2)
        self.assertEqual(report["outcomes"]["1"]["delay_s"], 562)
        self.assertFalse(report["outcomes"]["1"]["saw_running"])
        self.assertEqual(report["outcomes"]["1"]["action"], "inspect_failure")
        self.assertEqual(report["outcomes"]["2"]["action"], "verify_outputs")
        records["1"]["account"] = "other"
        with self.assertRaises(ValueError):
            replay({"key": g}, records)

    def test_shared_cadence_and_explicit_override(self):
        queued = batch.parse_rows("".join(row(j, "PENDING") for j in range(1, 5)))
        def interval():
            return batch.tick(groups, NOW, lambda *_: queued)["suggested_minutes"]
        groups = {"x": member(graph()), "y": member(graph(3))}
        for m in groups.values():
            m["last"] = NOW.isoformat()
        self.assertEqual(interval(), 30)
        groups["y"]["graph"]["startup_limit_s"] = 900
        self.assertEqual(interval(), 10)
        groups["x"]["graph"]["requested_min"] = 5
        self.assertEqual(interval(), 5)
