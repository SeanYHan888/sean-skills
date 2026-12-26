# Target Observation Adapters

Read the single section matching the target's authoritative control plane,
then Training signals. When the project has `.remote-monitor/adapter.md`
(`PLAN_FORMAT.md`, "Project adapter"), its commands and sources replace the
generic ones here. SSH is transport, not authority: use it to run the selected
adapter on the remote host.

Every adapter must resolve a stable target identity, current lifecycle state,
bounded new logs, the Training signals below, terminal-state mapping and the
declared exit checks. Telemetry systems such as W&B are supporting evidence
unless they also own the job lifecycle.

## Lifecycle by control plane

### Slurm

For dependent jobs read `SLURM.md`. Resolve every recorded job including
conditional and archive children before classifying the workflow.

- Run every Slurm command with `TZ=UTC`; Slurm prints the cluster's local
  zone otherwise, with no marker.
- Resolve identity and current state with `squeue`, then
  `scontrol show job <job_id>`.
- Use `sacct -j <job_id> -X -n -o State,ExitCode,Elapsed,NodeList` for
  completed or failed jobs and steps. `squeue` drops a job `MinJobAge` after
  it ends (300 s by default), so an empty `squeue` answer means ask `sacct`,
  not that the lookup failed.
- The completion waiter for Slurm is `scripts/slurm_waiter.py`
  (`HARNESSES.md`).
- Resolve `StdOut` and `StdErr` from scheduler metadata before reading bounded
  output.
- While PENDING: `squeue -j <id> -o '%T %r %S'` gives the reason and the
  scheduler's start estimate; `sprio -j <id>` the priority and its parts.
- Treat the scheduler's terminal state as lifecycle-authoritative; also require
  every exit check named by the plan.

### Kubernetes

- Resolve identity and state with `kubectl get job|pod` and
  `kubectl describe`.
- Read bounded or timestamped output with `kubectl logs`; include
  prior-container logs when restart evidence matters.
- Check conditions, restart counts, events, requested health probes and
  expected artifacts before classifying.

### Docker or Podman

- Resolve the exact container ID with `docker|podman inspect`.
- Use bounded `logs` and `stats --no-stream`.
- Confirm exit status, restart policy and count, health status, mounts and
  expected artifacts.

### systemd

- Resolve state with `systemctl show` or `systemctl status`.
- Read a bounded, timestamped journal segment with `journalctl`.
- Use unit result, exit status, activation state and declared artifacts as
  terminal evidence.

### Managed training platform

- Prefer the platform's job API or CLI over dashboard text or process-name
  searches.
- Resolve the exact project, run, attempt, region and immutable job identity.
- Use platform lifecycle state as authoritative and separately verify required
  checkpoints, metrics, exports and handoff artifacts.
- Do not treat an experiment-tracking run as the job owner unless the platform
  actually controls execution.

### Generic process

- Resolve the PID through submitted metadata or a unique
  parent/working-directory/configuration mapping, then inspect it with `ps`.
- Read bounded logs from resolved process metadata or application
  configuration.
- Combine process existence with start time, exit record, heartbeat, resource
  signals and declared artifacts; PID existence alone is not progress.

### Custom batch system

- Prefer its status API or CLI over process-name searches.
- Resolve scheduler-owned output paths and terminal states from that control
  plane.
- Record exact commands and evidence rules in the monitoring contract before
  the first iteration.

## Training signals

Use phase evidence in the project adapter. For existing plans honor the original
thresholds and approvals. For new plans use these defaults.

| Phase | Evidence and action |
| --- | --- |
| Queued | Reason and changed scheduler estimates. Show priority only when useful. DependencyNeverSatisfied needs a parent check. No training health while queued or suspended. |
| Starting | Verify allocation, current attempt and post-update marker with finite loss. Until confirmed use UNKNOWN. After the startup deadline (offline-v1 defaults to 15 min from allocation) verify an actual lack of progress before STALLED. |
| Training | Use completed steps and measured loss. Confirm no progress across observations and a fresh RUNNING lookup before STALLED (default 10 min). Nonfinite loss needs immediate investigation. Log age, unchanged stage, flat loss, inactive controller and missing telemetry alone never prove a stall. |
| Saving | Use the declared save interval, artifact progress and a measured save budget. Escalate a missed required save for verification. Keep a bounded deadline. |
| Finalizing | At the target step check the final checkpoint, fresh load, exit checks and accounting. Switch to the phase deadline. Never wait for an extra update. |
| Delivery | Track each dependent job and the individual model, log, privacy and tracker receipts. Use adapter-specific recovery proof. Preserve the original outcome. |

On missing, stale or contradictory evidence use UNKNOWN and name the gap.
For non-training work use the phase's own progress counter and deadline.
Record phase as progress.stage, step, total_steps, rate and ETA in progress,
and decision evidence, packet_sha256 and delivery status in cursor.

For optimizer trajectories use `python3 scripts/progress.py < snapshot.json`
on already verified evidence. Supply JSON with step, total, age (seconds
since the last completed update) and rows ending at step. Each row has
optimizer_step, training_loss and seconds_since_previous_optimizer_boundary.
Pass phase, startup_age, startup_limit, stall and confirmed when known.
Only set confirmed after a fresh check of the same running attempt.
Use a bounded contiguous tail covering at least 50 steps and recent saves.
Use baseline in seconds per step from comparable healthy history or an earlier
stable window. A median rate more than 20% below baseline is SLOW.
Pass save_every and optional save_cost in seconds to estimate remaining time
including periodic saves. Report final validation and delivery separately.
A missing baseline disables speed alarms. Raw timing spikes still count
towards elapsed time. The helper never certifies success.
