# Slurm dependencies inside an approved launch

During planning draw the graph, including fan-out and joins. For each node
record attempt, cluster/account, exact command and inputs, resource limits,
approval, parents, condition, checks, failure behavior and output location.
Separate individual approval phases. Submit deterministic children in advance
only inside a single explicitly approved launch that includes those children.
A human decision, fresh preflight, missing approval, changing input or artifact
verification outside the job is a phase boundary. Keep it out of the bundle.
Do not infer new authorization from a successful parent or a controller claim.

| Condition | Slurm behavior | Example |
| --- | --- | --- |
| `afterok:101:102` | Both jobs exited successfully | Aggregate two verified result sets |
| `afterany:101` | Parent ended, including failure | Preserve logs regardless of training outcome |
| `afternotok:101` | Slurm classified a failure | Collect diagnostics within the approved budget |

Multiple parents use AND. For diagnostics on each failure use one child per
parent. A success dependency can protect artifacts only if the producer or
an approved verification job fails closed on missing or invalid artifacts.
A failed train followed by successful log delivery remains a failed train.
Never use log delivery alone as an evaluation gate.

## Project submitter takes precedence

When the project owns submission, use its exact approved command through
`monitor_control once` (COORDINATION.md). Verify the implementation and
record the expected graph before launch. Never also use the native submitter.
For offline-v1 the project owns preflight, held jobs, reservations and release.
The GPU job and its CPU archive form one launch with `afterany:<train_id>`.
Record **both** returned IDs. Smoke verification, additional training and
evaluation retain their independent gates. No raw sbatch, scontrol or fallback
submission for this adapter. Existing runs are observation-only here.

## Native Slurm example

Only for a project explicitly using plain sbatch over a single SSH alias
without a required submitter. This example is one approved CPU reporting
phase. For training use the project preflight and submitter. Every submitted
job starts as soon as Slurm allows. A partial graph may leave running roots.

```json
{
  "attempt": "report-r1-a1",
  "host": "cluster-login",
  "cwd": "/scratch/example",
  "nodes": [
    {"name":"a","when":null,"parents":[],"script":"#!/bin/sh\n#SBATCH --time=00:02:00\nexec ./verify-a.sh\n"},
    {"name":"b","when":null,"parents":[],"script":"#!/bin/sh\n#SBATCH --time=00:02:00\nexec ./verify-b.sh\n"},
    {"name":"report","when":"afterok","parents":["a","b"],"script":"#!/bin/sh\n#SBATCH --time=00:02:00\nexec ./report.sh\n"}
  ]
}
```

1. Use an immutable JSON file in topological order. Keep inputs, external
   scripts, cwd, SSH alias and account pinned and verify them independently.
   Use a clean Slurm environment with no SBATCH overrides. Only single jobs
   and simple long-form resource directives are supported. No arrays,
   federated workflows, nested submissions or retries.
2. Run `python3 "$S/slurm_dag.py" "$BUNDLE"` for an offline preview.
   Include its digest, scripts and dependency options in the approval artifact.
   Check the approved digest against that artifact, never self-approve using
   preview output. No new approval is needed if already explicitly covered.
3. Only Phase Gate on an approved start, after entry, budget, identity and
   duplicate checks, may run
   `monitor_control slurm "$BUNDLE" --approved "$APPROVED_DIGEST"`.
   The helper submits scripts on stdin with `sbatch --parsable --no-requeue`
   and resolves each dependency from prior job receipts. Children request
   `--kill-on-invalid-dep=yes`. Include this cancellation behavior in the plan.
   An impossible branch is not a user-requested cancellation.
4. Capture every ID and the original edges in History. The helper keeps
   claims and receipts under `.remote-monitor/.control/attempt-<attempt>/`.
   Any timeout, missing ID, cluster mismatch, partial graph or held job
   stops submission. Reconcile read-only. Never replay the bundle, clear a
   claim, cancel siblings or edit an existing dependency as a monitoring step.

## Observation

Use the project status command and the Slurm adapter for **all** recorded
nodes. Compare IDs, user, account, job name, submission time and dependency
against receipts and `TZ=UTC scontrol show job <id>`. Slurm removes satisfied
edges. Use the original receipts plus accounting for completed nodes.
`Dependency` is a queued wait. `DependencyNeverSatisfied` is blocked and
needs a decision. Report the parent cause and affected children. Treat
conditional branches skipped by design according to the plan. Track remaining
archive work even after a training failure. Do not declare the bundle passed
until all required checks and outputs agree. Agent wakeups verify and report
the outcome. They never resubmit a child already owned by Slurm.

Reference: [Slurm sbatch dependencies](https://slurm.schedmd.com/sbatch.html#OPT_dependency).
