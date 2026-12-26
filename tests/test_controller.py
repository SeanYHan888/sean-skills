"""Local integration tests. All scheduler calls land in a temporary fake ssh."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from test_validate_state import state

SCRIPTS = Path(__file__).resolve().parents[1] / "skills/remote-training-monitor/scripts"


class ControllerTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.ctl = [sys.executable, str(SCRIPTS / "controller.py"), str(self.root)]
        self.env = dict(os.environ, PATH=str(self.root), MONITOR_TOKEN="")
        self.log = self.root / "calls"
        ssh = self.root / "ssh"
        ssh.write_text(f"""#!{sys.executable}
import sys, os, json
from pathlib import Path
assert 'MONITOR_TOKEN' not in os.environ
path = Path({str(self.log)!r})
with path.open("a") as f:
    print(json.dumps([sys.argv[1:], sys.stdin.read()]), file=f)
i = len(path.read_text().splitlines())
print("uncertain" if str(i) == os.getenv("FAIL") else str(i+40) + ";test")
""")
        ssh.chmod(0o700)
        self.bundle = self.root / "graph.json"
        self.nodes = [dict(name=k, when=w, parents=p, script="#!/bin/sh\n#SBATCH --time=00:01:00\ntrue\n")
                      for k, w, p in [("a", None, []), ("b", None, []),
                                      ("join", "afterok", ["a", "b"]), ("logs", "afterany", ["join"]),
                                      ("diagnose", "afternotok", ["b"])]]
        self.write_graph()

    def write_graph(self):
        self.bundle.write_text(json.dumps(dict(attempt="try1", host="test", cwd="/jobs", nodes=self.nodes)))
        self.digest = hashlib.sha256(self.bundle.read_bytes()).hexdigest()

    def call(self, *args, ok=True, data=None):
        proc = subprocess.run(self.ctl + list(args), capture_output=True, text=True, env=self.env, input=data)
        self.assertEqual(proc.returncode == 0, ok, proc.stderr)
        return proc.stdout.strip()

    def claim(self, owner="codex-1"):
        self.env["MONITOR_TOKEN"] = self.call("claim", owner)

    def test_race_readers_handoff_and_stale_wakes(self):
        self.assertIsNone(json.loads(self.call("who"))["owner"])
        self.assertFalse((self.root / ".remote-monitor").exists())
        commands = [subprocess.Popen(self.ctl + ["claim", n], stdout=subprocess.PIPE,
                                     stderr=subprocess.PIPE, text=True, env=self.env)
                    for n in ("claude-1", "opencode-1", "codex-1")]
        results = [p.communicate() for p in commands]
        self.assertEqual(sum(p.returncode == 0 for p in commands), 1)
        token = next(out.strip() for out, _ in results if out)
        self.assertNotIn(token, self.call("who"))
        self.call("run", "--", sys.executable, "-c", "exit(0)", ok=False)
        self.env["MONITOR_TOKEN"] = token
        self.call("begin", "heartbeat1")
        self.call("release", ok=False)
        self.call("end", "wrong", ok=False)
        self.call("end", "heartbeat1")
        self.call("handoff", "opencode-2")
        self.call("claim", "wrong", ok=False)
        self.claim("opencode-2")
        new = self.env["MONITOR_TOKEN"]
        self.env["MONITOR_TOKEN"] = token
        self.call("release", ok=False)
        self.call("recover", "old", "1", "--confirmed-quiescent", ok=False)
        self.env["MONITOR_TOKEN"] = new
        self.call("check")
        self.call("release")

    def test_busy_recovery_and_once(self):
        self.claim()
        proc = subprocess.Popen(self.ctl + ["run", "--", sys.executable, "-c",
                                "print('ready',flush=True);input()"], env=self.env,
                                stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        try:
            self.assertEqual(proc.stdout.readline().strip(), "ready")
            self.assertEqual(json.loads(self.call("who"))["owner"], "codex-1")
            self.call("recover", "new", "1", "--confirmed-quiescent", ok=False)
            self.call("release", ok=False)
        finally:
            proc.communicate("\n", timeout=5)
        original = self.env["MONITOR_TOKEN"]
        token = self.call("recover", "new", "1", "--confirmed-quiescent")
        self.env["MONITOR_TOKEN"] = original
        self.call("check", ok=False)
        self.env["MONITOR_TOKEN"] = token
        self.call("once", "try1", "--", sys.executable, "-c", "exit(1)", ok=False)
        self.call("once", "try1", "--", sys.executable, "-c", "exit(0)", ok=False)
        self.call("slurm", self.bundle, "--approved", self.digest, ok=False)
        self.assertFalse(self.log.exists())

    def test_atomic_state_and_legacy(self):
        sample = state()
        key = sample["target_key"]
        path = self.root / ".remote-monitor" / key / "state.json"
        path.parent.mkdir(parents=True)
        path.write_text(json.dumps(sample))
        old = path.read_bytes()
        digest = hashlib.sha256(old).hexdigest()
        self.claim()
        plan = path.with_name("plan.md")
        plan.write_text("---\ntarget_key: legacy\n---\ncoordination: writer-v1\n")
        self.call("save", key, digest, data=json.dumps(sample), ok=False)
        self.assertEqual(old, path.read_bytes())
        plan.write_text("---\ncoordination: writer-v1\n---\n")
        self.call("save", key, "new", data=json.dumps(sample), ok=False)
        self.call("save", key, digest, data="{}", ok=False)
        self.assertEqual(old, path.read_bytes())
        sample["next_action"] = "read"
        self.call("save", key, digest, data=json.dumps(sample))
        self.call("save", key, digest, data=old.decode(), ok=False)
        self.assertEqual(json.loads(path.read_text()), sample)

    def test_documented_example_and_managed_creation(self):
        example = (SCRIPTS.parent / "SLURM.md").read_text().split("```json\n")[1].split("```")[0]
        self.bundle.write_text(example)
        output = subprocess.check_output([sys.executable, SCRIPTS / "slurm_dag.py", self.bundle],
                                         text=True, env=self.env)
        self.assertIn("--dependency=afterok:<a>:<b>", json.loads(output)["commands"]["report"])
        key = state()["target_key"]
        self.claim()
        path = self.root / ".remote-monitor" / key
        path.mkdir()
        (path / "plan.md").write_text("---\ncoordination: writer-v1\n---\n")
        self.call("save", key, "new", data=json.dumps(state()))
        self.assertEqual(json.loads((path / "state.json").read_text()), state())
        self.assertFalse(self.log.exists())

    def test_graph_preview_binding_and_fan_in(self):
        result = subprocess.check_output([sys.executable, SCRIPTS / "slurm_dag.py", self.bundle],
                                         text=True, env=self.env)
        self.assertEqual(json.loads(result)["sha256"], self.digest)
        self.call("slurm", self.bundle, "--approved", self.digest, ok=False)
        self.claim()
        self.call("slurm", self.bundle, "--approved", "0"*64, ok=False)
        self.assertFalse(self.log.exists())
        self.call("slurm", self.bundle, "--approved", self.digest)
        calls = [json.loads(line) for line in self.log.read_text().splitlines()]
        self.assertEqual(len(calls), 5)
        for i, dep in enumerate(("afterok:41:42", "afterany:43", "afternotok:42"), 2):
            self.assertIn("--dependency=" + dep, calls[i][0][-1])
            self.assertIn("--kill-on-invalid-dep=yes", calls[i][0][-1])
            self.assertEqual(calls[i][1], self.nodes[i]["script"])
        self.call("slurm", self.bundle, "--approved", self.digest, ok=False)
        self.assertEqual(len(self.log.read_text().splitlines()), 5)

    def test_lost_reply_stops_and_forbids_replay(self):
        self.claim()
        self.env["FAIL"] = "2"
        for _ in range(2):
            self.call("slurm", self.bundle, "--approved", self.digest, ok=False)
        self.assertEqual(len(self.log.read_text().splitlines()), 2)
        root = self.root / ".remote-monitor/.control/attempt-try1"
        self.assertEqual((root / "a.receipt").read_text().strip(), "41;test")
        self.assertTrue((root / "b.claim").exists())
        self.assertFalse((root / "b.receipt").exists())

    def test_invalid_graph_fails_before_first_submit(self):
        self.claim()
        original = self.nodes[2]
        for change in [dict(name="a"), dict(parents=["join"]), dict(parents=["a", "a"]),
                       dict(when="always"), dict(script="#!/bin/sh\n#SBATCH -d afterany:123")]:
            self.nodes[2] = dict(original, **change)
            self.write_graph()
            self.call("slurm", self.bundle, "--approved", self.digest, ok=False)
        self.assertFalse(self.log.exists())
