---
name: remote-job-preflight
description: Check readiness before launching a new remote training attempt. Verify an approved packet, a current machine-readable receipt and the first completed optimizer step. Use with Remote Training Monitor and Phase Gate.
license: MIT
---

# Remote Job Preflight

Resolve this skill's real directory before following sibling references.
Apply `../remote-training-monitor/COORDINATION.md` first for any writes.
Readers may inspect and report only. Preserve legacy plans and waiters.
For Slurm dependencies follow `../remote-training-monitor/SLURM.md`.

Preflight may read evidence. It cannot submit, repair, cancel, change credentials,
create a heartbeat or turn a readiness receipt into user approval.

## When planning

For new training attempts record the adapter's contract version, attempt ID,
immutable launch inputs, resource ceiling, output destinations, approved phase
commands, evidence paths, startup deadline and existing wake mechanism. Preserve
the contracts of queued jobs, active plans and earlier attempts. Never migrate
them as a side effect of an observation.

Separate three conditions.

1. **Authorized** means the user approved this exact phase and packet. Keep
   that evidence separate from all technical checks.
2. **Ready** means the project gate just passed for these exact inputs. Verify
   identity, code, environment, data, model and reference revisions, tokenizer
   cache, topology, temp paths and free space. Cache expensive probes only for
   matching fingerprints. Recheck mutable requirements at submit and allocation.
   A fully local training phase requires no live tracker or Hub credentials.
   Check those at their consuming CPU phases.
3. **Started** requires a completed optimizer update with finite loss from the
   current attempt. Queue position, process liveness, CUDA allocation and a
   pre-optimizer callback are insufficient. Until then report initializing
   with health UNKNOWN, or STALLED when the plan's startup deadline expires.

## Applying the gate

For LSC-DPO offline-v1 follow the checkout's `docs/training-adapter.md`.
Run its preflight immediately before GPU submission. Check the JSON with
`python3 <this skill dir>/scripts/check_receipt.py RECEIPT --packet SHA256 --run ATTEMPT`.
Use the expected hash from the user approval and the attempt from the plan.
Only the project submitter can launch. It repeats the checks inside submit.

For another project use its declared preflight and evidence format. If a
required check is missing, stale, mismatched or failed, report the failed
condition and the next permitted check. Block that launch. With an uncertain
submission, reconcile scheduler and attempt receipts first. Never submit twice.

## After submission

Keep readiness checks at the consuming phase. For offline GPU training
record packet and attempt identities, the completed-update marker, expected
step count, save cadence and a startup deadline measured from allocation.
Use comparable prior timings for the baseline. Leave it unknown otherwise.
Recheck account and destination at delivery. A CPU data check proves only
the inputs it read.

On each existing queued observation recheck mutable requirements using the
read-only adapter. Report drift promptly. Leave the job and heartbeat intact.
At allocation verify job and packet identities. Check the first step on the
existing waiter or cadence using the plan's bounded startup deadline. Keep the
training outcome separate from tracker, model and log delivery. Failed delivery
requires an authorized CPU recovery, never a training retry.
