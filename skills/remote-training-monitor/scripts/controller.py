#!/usr/bin/env python3
"""Cooperative single writer for one local project. Readers need no lock."""
import argparse
from datetime import datetime, timezone
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import subprocess
import sys
import tempfile

import slurm_dag
import validate_state


def name(value):
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]{0,127}", value):
        raise ValueError("expected a short, filesystem-safe identifier")
    return value


def atomic(path, value):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as temp:
        temp.write(json.dumps(value, sort_keys=True, indent=2).encode())
        temp.write(b"\n")
        temp.flush()
        os.fsync(temp.fileno())
    os.replace(temp.name, path)


def read(path):
    try:
        return json.loads(path.read_text())
    except FileNotFoundError:
        return None


def snapshot(path):
    if not path.exists():
        return {"generation": 0, "owner": None, "pending": None}
    value = read(path)
    if not isinstance(value, dict) or not {"generation", "owner", "pending"} <= value.keys():
        raise ValueError("invalid controller state")
    return value


def managed_path(root, key):
    folder = root / name(key)
    path = folder / "state.json"
    if folder.is_symlink() or path.is_symlink():
        raise ValueError("symlinked state")
    plan = folder / "plan.md"
    if plan.is_symlink() or not plan.is_file():
        raise ValueError("missing managed plan")
    header = plan.read_text().splitlines()
    if (not header or header[0] != "---" or "---" not in header[1:]
            or "coordination: writer-v1" not in header[1:header.index("---", 1)]):
        raise ValueError("legacy plan, leave existing monitor untouched")
    return path


def save_state(root, key, expected):
    path = managed_path(root, key)
    old = path.read_bytes() if path.exists() else None
    if expected != ("new" if old is None else hashlib.sha256(old).hexdigest()):
        raise ValueError("state changed, read again")
    value = json.load(sys.stdin)
    schema = json.loads((Path(__file__).resolve().parents[1] / "state.schema.json").read_text())
    errors = []
    validate_state.check(value, schema, "state", errors)
    if not errors:
        validate_state.semantic(value, errors)
    if errors or value["target_key"] != key:
        raise ValueError(errors[0] if errors else "wrong target key")
    atomic(path, value)


def project_root(path):
    project = Path(path).resolve(strict=True)
    if not project.is_dir():
        raise ValueError("project must be a directory")
    # Linked Git worktrees must converge on the same controller and board.
    if (project / ".git").is_file():
        common = Path(subprocess.check_output(
            ["git", "-C", project, "rev-parse", "--path-format=absolute", "--git-common-dir"],
            text=True).strip()).resolve(strict=True)
        if common.name != ".git":
            raise ValueError("specify the main project directory")
        project = common.parent
    return project


def timestamp():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def instant(value):
    if not isinstance(value, str):
        raise ValueError("missing observation time")
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("observation needs a timezone")
    return parsed


def wake_action(root, writer, args):
    """One journal per waiter. Keep all keys visible across a partial handoff."""
    path = root / ".control" / ("wake-" + args.wake + ".json")
    if path.is_symlink():
        raise ValueError("unsafe journal")
    journal = read(path)
    if args.action == "detect":
        if path.exists():
            raise ValueError("wake id already used")
        observations = json.load(sys.stdin)
        if not isinstance(observations, list) or not observations:
            raise ValueError("empty wake")
        entries = {}
        for row in observations:
            key = name(row["key"])
            state = read(managed_path(root, key)) or {}
            attempt = state.get("current_attempt") or {}
            if (key in entries or state.get("target_key") != key
                    or state.get("cursor", {}).get("wake_id") != args.wake
                    or attempt.get("job_id") != row["job"]
                    or attempt.get("control_plane") != "slurm"):
                raise ValueError("unbound or duplicate waiter key")
            monitor = state.get("monitor", {})
            if monitor.get("state") != "WATCHING" and monitor != {"state": "OFF", "reason": "draft"}:
                continue  # A stopped key must not discard another key's wake.
            entries[key] = dict(job=row["job"], codes=row["codes"],
                                attempt=attempt["attempt_id"], revision=state["plan_revision"])
        if not entries:
            return
        journal = dict(wake=args.wake, generation=writer["generation"],
                       detected_at=timestamp(), entries=entries)
    else:
        if not journal or args.key not in journal["entries"]:
            raise ValueError("unknown wake or key")
        entry = journal["entries"][args.key]
        state = read(managed_path(root, args.key)) or {}
        attempt = state.get("current_attempt") or {}
        if entry.get("handled_at"):
            raise ValueError("already handled")
        if (state.get("target_key") != args.key or attempt.get("job_id") != entry["job"]
                or attempt.get("attempt_id") != entry["attempt"]
                or state.get("plan_revision") != entry["revision"]
                or state.get("cursor", {}).get("wake_id") != args.wake
                or state.get("cursor", {}).get("observed_wake") != args.wake
                or instant(state.get("last_observed")) < instant(journal["detected_at"])
                or instant(state["last_observed"]) > datetime.now(timezone.utc)):
            raise ValueError("save a fresh matching observation before acknowledging")
        entry.update(handled_at=timestamp(), handled_generation=writer["generation"],
                     observed_at=state["last_observed"], outcome=state["run_state"])
    atomic(path, journal)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    ops = parser.add_subparsers(dest="action", required=True)
    for op in ("who", "check", "release"):
        ops.add_parser(op)
    for op in ("claim", "handoff", "recover"):
        p = ops.add_parser(op)
        p.add_argument("session", type=name)
        if op == "recover":
            p.add_argument("generation", type=int)
            p.add_argument("--confirmed-quiescent", required=True, action="store_true")
    for op in ("begin", "end"):
        ops.add_parser(op).add_argument("operation", type=name)
    p = ops.add_parser("save")
    p.add_argument("key", type=name)
    p.add_argument("expected", help="current state file SHA-256 or new")
    for op in ("run", "once"):
        p = ops.add_parser(op)
        if op == "once":
            p.add_argument("attempt", type=name)
        p.add_argument("command", nargs=argparse.REMAINDER)
    for op in ("detect", "ack"):
        p = ops.add_parser(op)
        p.add_argument("wake", type=name)
        if op == "ack":
            p.add_argument("key", type=name)
    p = ops.add_parser("slurm")
    p.add_argument("bundle", type=Path)
    p.add_argument("--approved", required=True, help="approved bundle SHA-256")
    a = parser.parse_args()
    token = os.environ.pop("MONITOR_TOKEN", "")
    project = project_root(a.project)
    root = project / ".remote-monitor"
    folder = root / ".control"
    record = folder / "writer.json"
    if any(path.is_symlink() for path in (root, folder, record, folder / "lock")):
        raise ValueError("unexpected symlink in controller paths")
    if a.action == "who":
        current = snapshot(record)
        current.pop("digest", None)
        print(json.dumps(dict(current, project=str(project))))
        return
    if a.action == "claim":
        folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    elif not record.is_file():
        raise ValueError("no controller, read only")
    with (folder / "lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        current = snapshot(record)
        op = a.action
        if op in ("claim", "recover"):
            if op == "claim":
                if current["owner"] or current.get("next") not in (None, a.session):
                    raise ValueError("controller held or reserved, read only")
            elif not current["owner"] or current["generation"] != a.generation:
                raise ValueError("stale recovery request")
            token = secrets.token_hex(32)
            atomic(record, dict(owner=a.session, generation=current["generation"] + 1,
                                digest=hashlib.sha256(token.encode()).hexdigest(), pending=None))
            print(token)
            return
        if not token or not current["owner"] or not secrets.compare_digest(
                hashlib.sha256(token.encode()).hexdigest(), current.get("digest", "")):
            raise ValueError("reader or stale writer")
        if current["pending"] and op != "end":
            raise ValueError("unresolved external action, reconcile first")
        if op in ("handoff", "release"):
            atomic(record, dict(owner=None, generation=current["generation"], pending=None,
                                next=a.session if op == "handoff" else None))
        elif op in ("begin", "end"):
            if op == "end" and current["pending"] != a.operation:
                raise ValueError("mismatched external action")
            current["pending"] = a.operation if op == "begin" else None
            atomic(record, current)
        elif op in ("detect", "ack"):
            wake_action(root, current, a)
        elif op == "save":
            save_state(root, a.key, a.expected)
        elif op == "slurm":
            slurm_dag.submit(a.bundle, a.approved, folder, lock.fileno())
        elif op in ("run", "once"):
            cmd = a.command[1:] if a.command[:1] == ["--"] else a.command
            if not cmd:
                raise ValueError("missing foreground command")
            if op == "once":
                # A crash or lost reply leaves an immutable reservation.
                with (folder / ("attempt-" + a.attempt)).open("x") as handle:
                    print(current["generation"], file=handle, flush=True)
                    os.fsync(handle.fileno())
            return subprocess.run(cmd, pass_fds=(lock.fileno(),)).returncode
        else:
            print("writer", current["owner"], current["generation"])


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        sys.exit(f"controller blocked: {error}")
