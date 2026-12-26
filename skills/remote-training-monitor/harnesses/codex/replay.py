"""Simulate shared ticks from final UTC sacct rows and groups of verified graph projections."""
import argparse
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path

from batch import FINAL, parse_rows, require, tick, validate_graph


def utc(text):
    return datetime.strptime(text, "%Y-%m-%dT%H:%M:%S").replace(tzinfo=timezone.utc)


def reconstruct(row, now):
    """Only submission, allocation and terminal times are known. Hide future outcomes."""
    if now >= utc(row["end"]):
        return row
    allocated = row["start"] not in ("", "None", "Unknown") and now >= utc(row["start"])
    return dict(row, state="RUNNING" if allocated else "PENDING",
                start=row["start"] if allocated else "Unknown", end="Unknown", code="", reason="")


def replay(graphs, history):
    """One cohort starts at its latest submission. Retire keys after accounting is complete."""
    require(graphs and len({g["host"] for g in graphs.values()}) == 1, "expected one host per cohort")
    ids = set().union(*(validate_graph(g) for g in graphs.values()))
    require(all(history[j] and history[j]["state"] in FINAL for j in ids), "need terminal accounting")
    now = max(utc(history[j]["submit"]) for j in ids)
    finish = max(utc(history[j]["end"]) for j in ids)
    active = {key: dict(graph=dict(g, handled={}), last=None, interval=10, digest=None)
              for key, g in graphs.items()}
    actions, saw_running = {}, set()
    ticks = individual = 0
    while active:
        individual += len(active)
        ticks += 1
        result = tick(active, now, lambda _, jobs: {j: reconstruct(history[j], now) for j in jobs})
        for key, report in result["members"].items():
            for job, node in report["nodes"].items():
                require(node["action"] != "reconcile", "identity, edge or accounting mismatch")
                if node["state"] == "RUNNING":
                    saw_running.add(job)
                if node["state"] in FINAL and job not in actions:
                    actions[job] = dict(action=node["action"], saw_running=job in saw_running,
                                        delay_s=int((now - utc(history[job]["end"])).total_seconds()))
            if report["outstanding"]:
                active[key].update(interval=result["suggested_minutes"], last=now.isoformat())
                active[key]["graph"]["handled"] = report["nodes"]
            else:
                del active[key]
        require(now < finish or not active, "incomplete replay")
        now += timedelta(minutes=result["suggested_minutes"])
    require(set(actions) == ids, "lost terminal node")
    return dict(shared_reads=ticks, separate_reads_same_schedule=individual, outcomes=actions)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("history", type=Path)
    p.add_argument("cohorts", type=Path, help="JSON list of key-to-graph mappings")
    args = p.parse_args()
    try:
        history = parse_rows(args.history.read_text())
        print(json.dumps([replay(group, history) for group in json.loads(args.cohorts.read_text())], indent=2))
    except (ValueError, KeyError, TypeError, AttributeError, OSError) as exc:
        p.exit(2, f"Cannot replay: {exc}\n")
