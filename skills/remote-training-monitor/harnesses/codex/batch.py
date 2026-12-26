"""Read-only Codex fallback for Slurm. Reconcile one shared thread tick.
No timers, launches, retries, file writes or verdicts about scientific success.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys

CORE = Path(__file__).resolve().parents[2] / "scripts"
sys.path.insert(0, str(CORE))
import controller
import validate_state

FIELDS = "JobIDRaw,JobName%128,Account,User,State,ExitCode,Submit,Start,End,Reason"
FINAL = {"COMPLETED", "CANCELLED", "FAILED", "TIMEOUT", "OUT_OF_MEMORY", "NODE_FAIL",
         "PREEMPTED", "BOOT_FAIL", "DEADLINE", "REVOKED", "SPECIAL_EXIT"}
ACTIVE = {"PENDING", "RUNNING", "CONFIGURING", "COMPLETING", "SUSPENDED", "REQUEUED",
          "REQUEUE_HOLD", "REQUEUE_FED", "RESIZING", "STAGE_OUT", "SIGNALING"}


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def validate_graph(graph):
    """Only read back registered DAGs. Edges are original receipt evidence."""
    seen = set()
    controller.name(graph["host"])
    require(graph["nodes"] and graph["account"] and graph["user"], "incomplete identity")
    for node in graph["nodes"]:
        job = node["job"]
        require(re.fullmatch(r"[1-9][0-9]*", job) and job not in seen, "duplicate or invalid job")
        require(node["name"] and node["role"] and
                re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d", node["submit"]), "missing job identity")
        parents = node["parents"]
        require(isinstance(parents, list) and set(parents) <= seen and len(set(parents)) == len(parents),
                "parents must be unique earlier jobs")
        require(node["when"] in ("afterany", "afterok", "afternotok") if parents else node["when"] is None,
                "missing or invalid edge")
        seen.add(job)
    return seen


def parse_rows(text):
    result = {}
    for line in text.splitlines():
        if not line.strip():
            continue
        fields = line.split("|")
        require(len(fields) == 10, "incomplete accounting row")
        job, name, account, user, state, code, submit, start, end, reason = fields
        # Ambiguous history for one job is never resolved by picking the first row.
        result[job] = None if job in result else dict(
            name=name, account=account, user=user, state=state.split(" ", 1)[0],
            code=code, submit=submit, start=start, end=end, reason=reason)
    return result


def lookup(host, jobs):
    controller.name(host)
    require(jobs and all(re.fullmatch(r"[1-9][0-9]*", x) for x in jobs), "bad job list")
    command = "TZ=UTC sacct -X -n -P -j " + ",".join(sorted(jobs)) + " -o " + FIELDS
    result = subprocess.run(["ssh", "-n", "-o", "BatchMode=yes", "-o", "ConnectTimeout=15", host, command],
                            capture_output=True, text=True, check=True, timeout=45,
                            env={k: v for k, v in os.environ.items() if k != "MONITOR_TOKEN"})
    return parse_rows(result.stdout)


def reconcile(graph, rows):
    validate_graph(graph)
    observations = {}
    for node in graph["nodes"]:
        job = node["job"]
        row = rows.get(job)
        result = dict(role=node["role"], state="UNKNOWN", action="reconcile")
        observations[job] = result
        if (not row or row["name"] != node["name"] or row["submit"] != node["submit"]
                or row["account"] != graph["account"] or row["user"] != graph["user"]):
            continue
        state = row["state"]
        if state not in FINAL | ACTIVE:
            continue
        result["state"] = state
        parents = [observations[p] for p in node["parents"]]
        if state in FINAL:
            result["exit"] = row["code"]
            if row["end"] in ("", "Unknown", "None") or not re.fullmatch(r"[0-9]+:[0-9]+", row["code"]):
                continue
            if state == "CANCELLED":
                result["action"] = "verify_stop"
            elif state == "COMPLETED" and row["code"] == "0:0":
                result["action"] = "verify_outputs"
            else:
                result["action"] = "inspect_failure"
        elif state == "PENDING":
            result["action"] = "queued"
            if row["reason"] == "DependencyNeverSatisfied":
                result["action"] = "blocked"
            elif parents and any(p["state"] not in FINAL for p in parents):
                result["action"] = "waiting_for_parent"
        elif state == "RUNNING":
            result["action"] = "check_progress"
        else:
            result["action"] = "check_scheduler"
        # Parent and child can both finish between wakes. Verify both, even on afterany failure.
        if parents and state in {"RUNNING", "COMPLETED"}:
            eligible = all(p["state"] in FINAL for p in parents)
            if node["when"] == "afterok":
                eligible &= all(p["action"] == "verify_outputs" for p in parents)
            elif node["when"] == "afternotok":
                eligible &= all(p["action"] == "inspect_failure" for p in parents)
            if not eligible:
                result["action"] = "reconcile"
    return observations


def members(project, keys, heartbeat, thread, generation):
    root = controller.project_root(project) / ".remote-monitor"
    writer = controller.snapshot(root / ".control/writer.json")
    require(writer["owner"] and writer["generation"] == generation and not writer["pending"],
            "stale, absent or busy controller")
    require(keys and len(set(keys)) == len(keys), "missing or duplicate keys")
    schema = json.loads((CORE.parent / "state.schema.json").read_text())
    active, inactive = {}, []
    for key in keys:
        path = controller.managed_path(root, key)
        raw = path.read_bytes()
        state = json.loads(raw)
        errors = []
        validate_state.check(state, schema, "state", errors)
        if not errors:
            validate_state.semantic(state, errors)
        require(not errors and state["target_key"] == key, "invalid state for " + key)
        if state["monitor"]["state"] in ("WAITING", "OFF"):
            inactive.append(key)
            continue
        hb = state["heartbeat"] or {}
        cursor = state["cursor"]
        graph = cursor["codex"]
        require(hb.get("harness") == "codex" and hb["mode"] == "interval" and hb["id"] == heartbeat
                and graph["thread"] == thread and graph["generation"] == generation
                and graph["revision"] == state["plan_revision"]
                and controller.project_root(hb["project_dir"]) == root.parent, "stale group or plan")
        require(graph["packet"] == cursor["packet_sha256"]
                and re.fullmatch("[0-9a-f]{64}", graph["packet"]), "packet mismatch")
        attempt = state["current_attempt"]
        require(attempt["control_plane"] == "slurm" and graph["attempt"] == attempt["attempt_id"]
                and attempt["job_id"] in validate_graph(graph), "attempt mismatch")
        active[key] = dict(graph=graph, interval=hb["interval_min"], last=state["last_observed"],
                           digest=hashlib.sha256(raw).hexdigest())
    # A stale key list must never suggest pausing the timer for an unseen active sibling.
    for path in root.glob("*/state.json"):
        if path.parent.name in keys or path.parent.is_symlink() or path.is_symlink():
            continue
        other = json.loads(path.read_text())
        hb = other.get("heartbeat") or {}
        if (hb.get("harness") == "codex" and hb.get("mode") == "interval"
                and other.get("monitor", {}).get("state") in ("WATCHING", "RECOVERING")
                and other.get("cursor", {}).get("codex", {}).get("thread") == thread):
            raise ValueError("unlisted member or competing timer, reconcile group")
    return active, inactive


def tick(active, now, read_host):
    grouped, failures, snapshots = {}, {}, {}
    for member in active.values():
        graph = member["graph"]
        ids = grouped.setdefault(graph["host"], set())
        jobs = validate_graph(graph)
        require(not ids.intersection(jobs), "job covered more than once")
        ids.update(jobs)
    for host, jobs in grouped.items():
        try:
            snapshots[host] = read_host(host, jobs)
        except (OSError, ValueError, subprocess.SubprocessError) as exc:
            failures[host] = type(exc).__name__
            snapshots[host] = {}
    reports, intervals = {}, []
    for key, member in active.items():
        graph = member["graph"]
        results = reconcile(graph, snapshots[graph["host"]])
        last = controller.instant(member["last"]) if member["last"] else None
        elapsed = (now - last).total_seconds() if last else None
        require(elapsed is None or elapsed >= 0, "future last_observed")
        previous = graph.get("handled", {})
        changed = [j for j, v in results.items() if previous.get(j) != v]
        overdue = elapsed is not None and elapsed > 2 * member["interval"] * 60
        pending = [j for j, v in results.items() if v["state"] not in FINAL]
        verify = [j for j, v in results.items() if v["action"] in
                  ("blocked", "inspect_failure", "verify_stop", "reconcile", "verify_outputs")]
        urgent = overdue or any(v["action"] not in ("queued", "waiting_for_parent") for v in results.values())
        # A long queue gives no guarantee that the next allocation is far away.
        # Keep a ten-minute observation budget for the project's 15-minute startup check.
        startup = graph.get("startup_limit_s")
        if startup is not None:
            require(type(startup) is int and startup >= 60, "invalid startup deadline")
        default = 10 if urgent else 30
        if startup and any(v["state"] == "PENDING" and v["role"] == "train" for v in results.values()):
            default = min(default, 10, startup // 60)
        if any(v["state"] == "PENDING" and v["role"] in ("prepare", "recovery") for v in results.values()):
            default = min(default, 10)
        minutes = graph.get("requested_min", default)
        require(type(minutes) is int and minutes >= 1, "invalid cadence")
        intervals.append(minutes)
        reports[key] = dict(nodes=results, changed=changed, verify=verify, outstanding=pending,
                            overdue=overdue, state_sha256=member["digest"])
    # Only a fresh pass over saved member states can recommend pausing.
    return dict(observed_at=now.isoformat(), hosts=len(grouped), errors=failures, members=reports,
                suggested_minutes=min(intervals, default=None), no_active_members=not active)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("project", type=Path, nargs="?")
    p.add_argument("--id")
    p.add_argument("--thread")
    p.add_argument("--generation", type=int)
    p.add_argument("keys", nargs="*")
    p.add_argument("--foreground", type=Path, help="verified key-to-graph JSON without timer binding")
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true", help="verify membership without observing jobs")
    mode.add_argument("--observe", action="store_true", help="read Slurm once per host")
    mode.add_argument("--snapshot", type=Path, help="offline PSV replay for one host")
    args = p.parse_intermixed_args()
    if args.foreground:
        require(not (args.project or args.keys or args.id or args.thread or args.generation or args.check),
                "foreground reads cannot bind or modify a timer")
        graphs = json.loads(args.foreground.read_text())
        require(isinstance(graphs, dict) and graphs, "missing graphs")
        active = {controller.name(key): dict(graph=graph, last=None, interval=10, digest=None)
                  for key, graph in graphs.items()}
        inactive = []
    else:
        require(args.project and args.id and args.thread and args.generation, "missing group identity")
        active, inactive = members(args.project, args.keys, args.id, args.thread, args.generation)
    if args.check:
        print(json.dumps(dict(active=sorted(active), inactive=inactive, no_active_members=not active)))
        return
    reader = lookup
    if args.snapshot:
        require(len({m["graph"]["host"] for m in active.values()}) <= 1, "one snapshot per host")
        rows = parse_rows(args.snapshot.read_text())

        def reader(host, jobs):
            return rows
    output = tick(active, datetime.now(timezone.utc), reader)
    output.update(inactive=inactive, mode="replay" if args.snapshot else "observation",
                  foreground=bool(args.foreground))
    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, TypeError, AttributeError, OSError, subprocess.SubprocessError) as exc:
        sys.exit(f"Cannot reconcile group: {exc}")
