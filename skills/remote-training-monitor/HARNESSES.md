# Harness capabilities

Read this file when creating, changing or resuming a monitor's heartbeat.
Inspect the callable background and scheduling tools and their documented
persistence, execution directory, interval limits and pause/update operations.
Detection is read-only: never create a timer or waiter as a capability probe.
An unknown runtime uses only capabilities it actually exposes.

For managed plans first follow `COORDINATION.md`. Only the current writer
can arm or change the heartbeat. Bind each wake to the owning session,
controller generation and private token file path. A missing or stale
binding makes the wake read-only. Do not merge legacy and managed waiters.

## Selection

Prefer a completion wake. It spends no agent turns while the job runs and
wakes the agent when there is something to verify. Use an interval timer only
when the runtime cannot re-invoke the agent on a background command's exit, or
when the user asks for periodic check-ins.

For an interval timer, prefer a verified durable mechanism when the job will
outlive the session. Use a session-bound mechanism when that is what the
runtime supplies, clearly stating when monitoring ends. A tool named cron or
background does not by itself establish durability. If persistence is unknown,
report it as unknown.

| Runtime | Heartbeat guidance |
| --- | --- |
| Claude Code | Completion wake. Run the waiter as one background shell command (background Bash, or the Monitor tool); the session is re-invoked when it exits. One waiter per session covers every watched key. Arm no scheduled wakeup, cron or loop beside it. The waiter is session-bound. For a requested `INTERVAL`, inspect the exposed scheduling tool's lifetime and limits, use durable routines only if explicitly supported, and treat session-only cron/wakeups as session-bound. |
| Codex desktop | For Slurm planning, start, grouped ticks and member changes read [the Codex adapter](harnesses/codex/GUIDE.md). Use its DAG-first fallback only without a verified completion callback. It replaces per-key timer handling. For other targets follow verified runtime capabilities and scheduling instructions. |
| OpenCode | Check the actual session tools for completion callbacks. Otherwise use a verified timer or bounded foreground wait. Report session limits. Slurm dependencies continue independently. |
| CLI, IDE or other runtime | Completion wake when the runtime re-invokes the agent on a background command's exit. Otherwise use an available scheduler or bounded session wait. Without a durable mechanism, explain the limitation and provide an operator-managed scheduling option if needed. |

Platform grouping rules apply to every timer change. For shared intervals,
iterate each active member using the same scheduler snapshot. Stopping,
waiting or finishing detaches that key. Pause only after checking the
remaining membership. Keep the existing timer for survivors.

## Completion wake

The waiter is one background shell command. It polls the control plane without
involving the agent and exits when the agent has something to verify. It is
read-only toward the target. A job's life has two waits with different
shapes, so the waiter has two stages; each exit is one agent wake. One waiter
can cover several runs ("Several runs, one waiter").

Every stage reads state by three rules:

- **Exit on a state it actually read.** A failed lookup (dropped SSH,
  scheduler timeout, accounting lag) means keep waiting.
- **A job the queue no longer lists is asked of accounting.** Schedulers drop
  a finished job from the queue view within minutes (Slurm's `squeue` after
  `MinJobAge`, 300 s by default), so an empty queue answer is not a failed
  lookup. Ask the accounting record (`sacct`) and exit on the state it
  reports; the lookup failed only when both are silent.
- **Times in UTC.** Run the control plane's commands in UTC (`TZ=UTC` for
  Slurm), which otherwise prints the cluster's local zone with no marker.
  Start estimates, start times and deadlines then compare without conversion.

### Queue stage (run state `QUEUED`)

Queue wait is unbounded and unknown in advance, so this stage has no deadline
derived from the job. It exits when the job **starts** (so the agent can do an
early health check and arm the run stage) or when it leaves the queue without
running (cancelled, failed at launch). A backstop of 24 hours, or the plan's
own figure, is the only time limit, and its exit says so.

- **Poll every 2–5 minutes.** The queue changes slowly and the control plane is
  shared.
- **Output.** Print the exit reason, the state read, and the queue reason and
  start estimate at the last poll, so the wake report's STATE line has them.

### Run stage (run state `RUNNING`)

Armed after the early health check. It exits when the current attempt leaves
its running states, when a stall rule fires, or at a deadline that starts
counting from the job's **start time**, never from submission.

- **Deadline.** The job's time limit plus a margin (10 min, or the plan's
  figure), measured from the start time the scheduler reports. Without a time
  limit, twice the remaining-duration estimate. Record it in the plan and on
  the MONITOR line as the backstop.
- **Phase exit.** When the current phase ends without its job terminating, add
  the appearance of that phase's exit artifact as an exit condition.
- **Stall rule.** Only use a marker that advances on completed work.
  For offline-v1 use first_step with the full optimizer_completed.json path
  and a startup deadline. After a verified update switch to status_file
  on that marker and stall=600 unless the plan overrides it. Never use
  run.json or stderr age alone. Recheck phase, step and scheduler before
  classifying. Switch to a finalization deadline at max_steps.
- **Poll interval.** One to five minutes.
- **Output.** Print the exit reason and the last state read. Distinct exit
  codes: 0 terminal state read, 3 deadline, 5 stall rule.

### Slurm: the bundled waiter

For Slurm, run `scripts/slurm_waiter.py` from this skill's directory as the
background command; write no loop of your own. It implements both stages and
the three rules, reads every job in one SSH call per poll, and on exit prints
the event, then each job's last state, queue reason and start time in UTC.
Give one job spec per Target Key:

```bash
python3 <this skill dir>/scripts/slurm_waiter.py --host <host> \
  'key=<target-key>,job=<job_id>,stage=queue'

python3 <this skill dir>/scripts/slurm_waiter.py --host <host> \
  'key=<target-key>,job=<job_id>,stage=run,deadline=<start + limit + margin, ISO 8601 UTC>,status_file=<remote path>,stall=<seconds>'
```

Use --poll (default 180 seconds) and --backstop-hours (default 24)
from the plan. Optional --log records changes, errors and recovery, with
FILE.latest for poll count and last successful probes. --debug-polls
keeps every poll. Use a private diagnostics path outside managed state.
Exit 0 means a transition or first marker, 6 a blocked dependency or
return to queue, 5 a possible stall, 3 a deadline, 4 a queue backstop,
2 usage error and 7 a failed wake receipt. Verify all keys on every exit.

### Durable evidence for new managed Slurm completion waiters

1. Before arming, choose a fresh wake identifier W for this one waiter.
   Bind cursor.wake_id=W and cursor.packet_sha256 on each covered state
   via controller save, preserving verified job and attempt IDs. Never reuse W.
   During initial setup keep the monitor OFF (draft) until verified.
2. Launch the single waiter with the options above plus --project "$P"
   and --wake "$W". Pass MONITOR_TOKEN from the private token file in the
   waiter environment only. The waiter removes it before spawning SSH.
   It acquires the writer lock only via controller detect at exit. Record
   the actual harness heartbeat ID and covers after verification. If it
   exited immediately, reconcile the receipt before reporting WATCHING.
3. Read the board on wake, resume and handoff. A local .remote-monitor/.control/wake-W.json
   records detection time, generation and all covered attempts, including
   siblings whose waiter was spent. Empty codes mean sibling coverage
   ended. Missing receipts or exit 7 require a read-only reconciliation.
   Never infer delivery, terminal state or permission from an event.
4. For each unmatched entry, the current writer verifies plan, revision,
   attempt, job, prior heartbeat and fresh evidence. For active keys save
   the observation, setting last_observed in UTC and cursor.observed_wake=W.
   Keep cursor.wake_id unchanged through acknowledgment.
   Then run `monitor_control ack "$W" "$KEY"` before advancing an attempt.
   Only processed keys leave the pending list. Record handling separately
   from user notification. Preserve stopped keys and stale wake no-ops.
   Never repeat a launch or repair in response to a pending receipt.
   Reconcile outstanding keys before arming one replacement.
5. A receipt survives a session exit after detection. A dead waiter cannot
   record future changes. If reliable re-invocation is unavailable, state
   the limitation and use one supported durable timer when authorized.
   Existing waiters and interval monitors keep their original contracts.

Other control planes follow the same two shapes and three rules, using the
lifecycle and accounting commands from their section of `ADAPTERS.md`.

### Several runs, one waiter

One session watching several Target Keys under `COMPLETION` runs one waiter
for all of them: one job spec per key, each in its own stage. It exits on the
first event of any key and names that key. Two waiters would wake the session
twice for one event and race on replacement, so a session never runs more
than one.

- **Record.** Each covered key's `state.json` records the same heartbeat id,
  with `covers` listing every key the waiter watches.
- **On exit.** Run `iterate <key>` for each key the exit names. Then arm one
  replacement over every covered key whose monitor is still `WATCHING`, each in
  its current stage (a key whose job started moves to the run stage), and
  record the new id and `covers` in each of their state files. The
  replacement is the same heartbeat for every key it covers.
- **Adding or removing a key.** A running waiter cannot change its jobs. To
  `start` another key, or to `stop` one, stop the live waiter and arm one
  replacement over the new set of keys. A key that leaves the set keeps no
  heartbeat.

When either stage exits, run `iterate <target-key>`. The exit is the prompt to
observe: completion is established only by the plan's exit checks, a start is
established by the Observation, and a stall exit is checked against the full
Training signals before health is `STALLED`. Watchdog's Iteration says when to
arm the next stage or a replacement.

A waiter dies with its session while the job continues. When arming one, tell
the user that closing the session ends the watch, and that `start` in a new
session observes first and then arms a new waiter if the job is still queued
or running.

## Establish or resume

After the Run Plan and its approval rule are satisfied:

1. Resolve the recorded heartbeat ID against the scheduler or background task
   list before creating anything. Reuse an existing matching heartbeat. A
   live waiter that covers other keys is replaced by one over all of them
   ("Several runs, one waiter"). If
   lookup is unavailable or ambiguous, report that uncertainty rather than
   create a potential duplicate.
2. On every explicit `start`, observe the current target, including when the
   recorded timer or waiter is already active, before reactivating a paused
   monitor or replacing a confirmed-expired session timer or waiter. Terminal
   outcomes and approval gates take precedence over reactivation.
3. Arm the heartbeat. Under `COMPLETION`, start the stage matching the run
   state: queue stage for `QUEUED`, run stage for `RUNNING`. Under `INTERVAL`,
   schedule `$remote-training-monitor iterate <target-key>` at Watchdog's
   selected cadence, preserving any required invocation namespace. Verify the
   execution directory can read the existing plan and state; a worktree is
   acceptable only when it can access that same state, not a divergent copy.
4. Verify and record the returned ID, wake mode, deadline or interval,
   lifetime and execution directory in `state.json`; set the monitor to
   `WATCHING`. Report success only after confirmation, in the
   `REPORT_FORMAT.md` shape. Keep unchanged observations quiet unless periodic
   reports were requested; report material changes, completion, failure, a
   start, or required action.

For updates or pauses, use the scheduler's supported operations on that ID;
pause a live waiter by stopping its background command; a waiter shared
with other keys is replaced by one over the keys that remain. Set the monitor field
before pausing. If the operation fails, preserve its ID and disclose the
failure; subsequent wakes must honor the no-op-wake guard. An `iterate` never
creates or replaces a timer, and arms a waiter only to replace one that has
already exited or to move from the queue stage to the run stage.

## Session-only interval fallback

Use the runtime's wait mechanism with its actual per-call limit. Bound the
total polling horizon in the plan and report that monitoring ends with the
session or that horizon. Do not claim monitoring is active after polling ends.

If the user needs operator-managed cron, supply a command with absolute
executable and project paths, safely quoted arguments and the required
environment. Validate the cadence expression: hourly is `0 * * * *`, not
`*/60 * * * *`. Explain that the operator installs it and that scheduler
availability and agent credentials must persist outside the interactive shell.
