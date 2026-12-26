"""Evaluate one offline optimizer snapshot. Read JSON from stdin, never contact a scheduler."""
import json
import math
import statistics
import sys


def finite(value):
    return type(value) in (int, float) and math.isfinite(value)


def diagnose(rows, step, total, *, phase="training", age=None, confirmed=False,
             startup_age=None, startup_limit=900, stall=600, baseline=None,
             save_every=None, save_cost=None, window=50):
    """Rows are a contiguous tail ending at the independently completed step."""
    def result(health, reason, **metrics):
        return dict(health=health, reason=reason, **metrics)

    if phase in ("queued", "suspended", "requeued"):
        return result(None, phase)
    if phase in ("saving", "finalizing", "archiving"):
        return result("UNKNOWN", "verify " + phase + " evidence")
    if phase not in ("training", "initializing"):
        raise ValueError("unknown phase")
    if (type(confirmed) is not bool or type(step) is not int or type(total) is not int or not 0 <= step <= total or total < 1
            or type(window) is not int or window < 1
            or any(not finite(x) or x <= 0 for x in (startup_limit, stall))
            or (baseline is not None and (not finite(baseline) or baseline <= 0))
            or (save_every is not None and (type(save_every) is not int or save_every < 1))
            or (save_cost is not None and (not finite(save_cost) or save_cost < 0))):
        raise ValueError("invalid step or thresholds")
    if not step:
        if finite(startup_age) and startup_age >= startup_limit and confirmed:
            return result("STALLED", "startup deadline exceeded")
        return result("UNKNOWN", "awaiting first completed update")
    if not rows or len(rows) > step:
        return result("UNKNOWN", "missing completed rows")
    intervals = []
    for index, row in enumerate(rows, step - len(rows) + 1):
        if type(row.get("optimizer_step")) is not int or row["optimizer_step"] != index:
            return result("UNKNOWN", "optimizer sequence mismatch")
        if "training_loss" not in row:
            return result("UNKNOWN", "missing loss")
        if not finite(row["training_loss"]):
            return result("STALLED", "invalid loss at step " + str(index))
        seconds = row.get("seconds_since_previous_optimizer_boundary")
        if finite(seconds) and seconds > 0:
            intervals.append((index, seconds))
    if step == total:
        return result("UNKNOWN", "verify final checkpoint and completion")
    if not finite(age) or age < 0:
        return result("UNKNOWN", "no reliable progress age")
    if age >= stall:
        return result("STALLED" if confirmed else "UNKNOWN", "no progress" if confirmed else "recheck progress")
    if len(rows) < window:
        return result("FINE", "completed update, warming up rate estimate")
    tail = intervals[-window:]
    if len(tail) != window or tail[0][0] != step - window + 1:
        return result("UNKNOWN", "incomplete timing window")
    seconds = statistics.median(t for _, t in tail)
    stats = dict(seconds_per_step=seconds, remaining_compute_s=seconds * (total - step))
    if save_every:
        extras = [max(0, t - seconds) for i, t in intervals if i > 1 and (i - 1) % save_every == 0]
        cost = statistics.median(extras) if extras else save_cost
        if cost is not None:
            # Include a save at the current boundary until the next step proves it finished.
            count = (total - 1) // save_every - (step - 1) // save_every
            stats["remaining_to_last_step_s"] = max(0, stats["remaining_compute_s"] + count * cost - age)
    slow = baseline is not None and seconds > baseline / 0.8
    return result("SLOW" if slow else "FINE", "median step duration", **stats)


if __name__ == "__main__":
    try:
        print(json.dumps(diagnose(**json.load(sys.stdin)), allow_nan=False))
    except (TypeError, ValueError, AttributeError) as exc:
        sys.exit(f"unverified input: {exc}")
