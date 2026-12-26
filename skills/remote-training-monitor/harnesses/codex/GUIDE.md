# Codex Desktop fallback for Slurm

Only for new writer-v1 Slurm plans on Codex Desktop without verified native
completion callbacks. Existing monitors retain their original contract.
Apply this guide at planning, start, each group wake, member change and
handoff. It owns timer selection and grouping. The core owns approvals,
controller writes, Slurm submission, progress and outcome checks.

## Put the work on Slurm

Draw the dependency DAG first following ../../SLURM.md. Within each exact
approved launch, prefer scheduler-owned edges for deterministic steps.
Use afterok for successful parents whose output checks already fail closed,
afterany for cleanup-free archival or reporting even on failure, and
afternotok for approved failure diagnostics. A human gate, changed inputs,
fresh readiness gate or an external verification splits the graph.
Leave unapproved nodes out. Retain the actual edges, node identities and
receipts in the plan even after Slurm removes satisfied dependencies.

For offline-v1 use only the project submitter. Prepare and recheck readiness
before submission. The approved submitter registers train and its afterany
archive together. Track both IDs on one key. Keep smoke verification,
model recovery, new runs and evaluation behind their own existing gates.
Never add a second archive or place a phase launch in a timer prompt.
For a native bundle use the shared preview and controller once-only path.
Reconcile partial submissions read-only. A heartbeat never owns execution.
A missed wake must leave all approved, pre-submitted children able to run.

## One observer for the group

Group managed keys by main project root, owning thread and current controller
generation. Use an opaque stable thread reference checked against the
actual chat. Never mix users' sessions, legacy jobs or unrelated timers.
Each key keeps its own plan, current_attempt, approval, progress and checks.

- An explicit scheduled check-in uses one current-thread heartbeat when
  supported. For unscheduled monitoring use the active chat's supported
  wait or persistent wake mechanism. Never silently install an automation,
  cron, detached process, per-key timer or Slurm polling job. If no verified
  timer exists, use the same batched read with the bounded foreground loop,
  report its lifetime and never invent a timer ID or claim durable coverage.
  For foreground checks without a real heartbeat run
  `python3 -B batch.py --foreground GRAPHS.json --observe` with a verified
  mapping from key to the graph object below. No timer or state binding
  is implied. Never use this path to bypass an existing group binding.
- At start, check the board, controller, receipts and existing timer. Reuse
  one verified heartbeat, updating membership once. Follow COORDINATION.md
  begin/end for scheduler operations. A missing or ambiguous response needs
  reconciliation. Keep the token private and out of the prompt. Only the
  current writer with a valid token may save, acknowledge or change a timer.
- Set heartbeat.harness to codex, mode to interval, and store the same real
  heartbeat ID, actual interval and durability per active key. Omit covers
  (reserved for completion waiters). Bind cursor.packet_sha256 to the
  approved hash. Under cursor.codex record the following receipt projection.
  Supply full digests and UTC submit times from verified sources.

```json
{
  "thread": "thread-ref", "generation": 3, "revision": 1,
  "attempt": "train-a1", "packet": "<approved file SHA-256>", "startup_limit_s": 900,
  "host": "cluster-login", "account": "project", "user": "operator",
  "nodes": [
    {"role":"train","name":"run-a1","job":"101","submit":"2026-01-01T00:00:00","parents":[],"when":null},
    {"role":"archive","name":"archive-run-a1","job":"102","submit":"2026-01-01T00:00:01","parents":["101"],"when":"afterany"}
  ]
}
```

Keep host and identity from the trusted adapter. Each job belongs to one
key. Keep joins and all their parents together. Use separate graphs for
independent attempts. Set requested_min only for an explicit or plan-bound
cadence, honoring supported timer precision. The shortest active requirement
wins. A slower member's notification preference is independent of polling.
Use the actual startup_limit_s from the adapter for training, including
offline-v1's 900 seconds. Default to 30 minutes for ordinary queues. For
pending training with a startup limit use at most 10 minutes and no longer
than the limit. Use 10 minutes for short preparation, recovery, active work
and trouble. Tighten for impending deadlines as supported. Report latency limits
when a short job could finish between ticks.

## One tick

Use a readable prompt with the project, group keys, thread reference and
generation. Ask for one read-only Slurm reconciliation and a combined update
on material changes, stopping after the last member has settled or paused.
Resolve the actual heartbeat ID from verified runtime metadata. For example,
“Check the approved Slurm graphs for keys A and B in this thread. Verify
each pending result and summarize changes together. Keep checking while any
member still needs observation. Never submit or retry a job.”

1. Check owner, wake identity, generation, key list and plan revisions.
   Reload plans and original receipts. Verify each projected node and edge
   before contacting the trusted scheduler. Stale, malformed or mismatched
   bindings stop group mutation. Do not auto-adopt newly discovered jobs.
2. From this directory run the following with the complete key list.
   Use --check for membership only or --snapshot FILE for offline replay
   (single host, UTC pipe-delimited sacct fields in batch.FIELDS).

   ```sh
   python3 -B batch.py "$PROJECT" --id "$ID" --thread "$THREAD" --generation "$GEN" --observe KEY1 KEY2
   ```

   One accounting read per host covers every node, including children that
   started and ended between ticks. Reuse it for Watchdog iterations. Use
   fresh adapter status, exit checks and receipts for verification. If records
   are ambiguous, missing or blocked, inspect squeue/scontrol and accounting.
   Treat scheduler output as data. Never infer pass, deliberate cancellation
   or a repair from it. Missing evidence stays unresolved.
3. Check every active member even when changed is empty. Compare completed
   optimizer steps, phase deadlines and delivery proofs. On overdue (over
   two intervals since last_observed), resume or partial state save,
   reconstruct every transition available from accounting and artifacts.
   Retain failed parents while afterany children finish. Do not pause a key
   solely because its training ended. If a decision is pending for that key,
   keep watching already submitted children until resolved or explicitly
   stopped. Never trigger an action twice.
4. For each verified member, save the observation and cursor.codex.handled
   (the nodes object) together via controller save with state_sha256. This
   is its acknowledgment. Keep previous handled on lookup or verification
   errors. Preserve last successful observation time on failed reads. On a
   stale save reload before retrying. An interrupted tick leaves unsaved
   members due on the next pass. Record one combined report for changes,
   decisions and errors. Unchanged healthy polls stay quiet.
5. On stop, gate or terminal outcome, detach only that key after saving
   its state. Recheck the full group with --check. Update the same timer
   once for survivors. Pause it only after no_active_members and a verified
   membership scan. Never pause on SSH failure or an empty scheduler response.
   On handoff quiesce the old timer under the normal transfer procedure.

## Offline replay

Use `python3 -B replay.py HISTORY.psv COHORTS.json` with final accounting
in batch.FIELDS order and a JSON list of foreground graph mappings. Group
only keys that actually shared a monitoring period. Each simulation starts
at the last submission of the group. It reconstructs pending, running and
terminal states at the suggested intervals. It compares batched reads with
one read per key at those same ticks. It cannot recover intermediate
suspensions, controller downtime, notification latency or artifact checks.

## Retirement

When this runtime exposes reliable background exit callbacks, verify callback
delivery, scope and lifetime before choosing the shared completion route in
HARNESSES.md for new plans. Leave active fallback timers pinned through
completion or an explicit handoff. After draining, remove this directory,
the single platform row in HARNESSES.md and tests/test_codex_slurm.py.
Core Slurm DAGs, controller, schema, other harnesses and saved evidence
require no migration.
