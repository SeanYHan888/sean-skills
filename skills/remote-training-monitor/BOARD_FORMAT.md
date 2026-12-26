# Run board

Run `python3 scripts/board.py PROJECT` in memory. The script resolves linked
worktrees to the main controller. It reads local state, unhandled wake receipts
and offline-v1 evidence/docs/*/receipts/submissions.json across registered
worktrees. Use --receipts FILE for additional same-format snapshots, --json for
structured lanes or --days N to adjust terminal history. Only the controller
may update the optional BOARD.md cache.

Show unacknowledged wakes and missing coverage before routine counts. Each
wake row is a reconciliation task, not an additional job. A spent waiter
cannot prove coverage. For a receipt to match, save the approved packet hash
in cursor.packet_sha256 alongside the Slurm job identity. A submission
snapshot records the state at its timestamp. Verify fresh scheduler status
via Watchdog when asked for live state. Never adopt or launch untracked jobs
on discovery. Show planned_source entries separately when configured.

Approved work is separate from queued jobs. Display user cancellations
separately from failures. Show the last observation and surface invalid
files without migrating legacy monitors. Keep delivery issues visible using
cursor.delivery and next_action. WAITING and needs-decision take priority.
