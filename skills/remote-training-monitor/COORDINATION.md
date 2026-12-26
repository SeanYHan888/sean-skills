# Shared controller for Claude Code, Codex and OpenCode

## Scope and compatibility

For **new plans** use `coordination: writer-v1` on its own line in the opening YAML block of plan.md. Keep the existing
state schema. A single controller owns all writer-v1 keys in a project, so a
shared waiter, board and adapter have the same owner. All other sessions are
readers. Run the helper locally with Python 3.9+ on macOS/Linux. All clients must
use the same project root and local filesystem. A linked Git worktree resolves
to the main checkout for coordination. Keep launch cwd separate.

Existing plans without this marker retain their original contract, IDs,
waiters, permissions and launch paths. Leave their scheduled wakes alone.
New sessions may inspect them read-only. Never claim, migrate, retime or
resubmit a legacy job on discovery. Check existing job IDs, attempt names,
receipts and waiter coverage before creating a plan. Never create a second
key for an existing target or combine legacy and managed waiters. Avoid
rewriting a shared adapter or board while a legacy writer uses it.

This is cooperative coordination among clients on one machine. Separate
clones, hosts and direct commands outside the helper are outside its lock.
Keep remote reservations and project approval gates. For independent hosts
without a common controller, route writes to the designated host only.

## Readers first

Resolve the actual skill folder through symlinks. Set S to its scripts folder
and P to the project's absolute root. Use the project returned by `who` for
all monitor files. Commands below use shell variables.

```sh
python3 "$S/controller.py" "$P" who
python3 "$S/board.py" "$P"
```

These commands work even while the controller is busy. Readers may validate
cached state, inspect logs and Slurm, preview a DAG or show a board in chat.
They never append History, move a cursor, save a board, create a heartbeat,
approve, submit, fix, release or cancel. A reader asked to mutate reports the
owner and the requested handoff. A stale wake exits without side effects.

## Writer lifecycle

1. Only on an authorized writing route, reconcile live identities and existing
   heartbeats. On a free project claim with a unique client + session ID.
   The controller uses nonblocking flock and a persistent generation. Create
   a new private token file for this session outside the project. Keep only
   its path in the owning wake's private context. Never print the token in
   reports, logs, plans or prompts. Do not share it with another session.
2. Restore that file for each authorized wake. Verify the original session,
   generation, project, heartbeat ID and covered keys. If any differ, stop
   read-only. No timer or elapsed time grants ownership.
3. Hold the lock through each write using the commands below. `check` alone
   is diagnostic. A busy lock, stale token, missing proof or uncertain reply
   stops the action. Re-read before deciding what is still needed.

```sh
# Once on claim. Keep this path in the owning session.
TOKEN_FILE=$(mktemp) || exit 1
python3 "$S/controller.py" "$P" claim "$SESSION" > "$TOKEN_FILE" || exit 1
# Define in each shell. Pass the token to the helper alone.
monitor_control() {
    MONITOR_TOKEN="$(cat "$TOKEN_FILE")" python3 "$S/controller.py" "$P" "$@"
}
monitor_control check
```

- For plan, History, adapter, board and other foreground edits, use
  `monitor_control run -- PROGRAM ARG...`. All mutations, including output
  redirection, must happen inside the guarded child. Use an atomic replace
  for files readers consume. Never spawn a detached mutator.
- For state use `monitor_control save "$KEY" "$OLD_SHA256" < candidate.json`.
  Supply the SHA-256 of the exact bytes read, or `new` for the first write.
  The helper checks for a stale snapshot, validates key and schema, then
  atomically replaces the file. Reload after conflicts.
- For an authorized project launch or retry use
  `monitor_control once "$ATTEMPT" -- PROGRAM ARG...`. Use the same immutable
  attempt identifier for all clients. The exclusive reservation survives
  crashes, command failures and handoffs. A missing response requires
  reconciliation. Never clear a reservation or mint an ID to bypass one.
- New managed Slurm completion waiters use the per-key wake journal in
  HARNESSES.md. The waiter may invoke controller detect with its original
  writer credential. A spent waiter has no remaining coverage. Reconcile
  every entry before advancing or replacing it. Only the current writer
  may acknowledge a saved observation, including after verified handoff.
- For client-native heartbeat tools that cannot run under the shell lock,
  reserve a unique operation with `monitor_control begin "$OP"`, call the
  tool once, verify its outcome and use `monitor_control end "$OP"`.
  A pending operation blocks other writes and normal handoff. Resolve an
  ambiguous result against the tool before ending it. Reconcile existing
  heartbeats before any replacement. A read-only waiter needs no long lock.
- Release when no managed monitors or mutations remain with
  `monitor_control release`. A monitoring stop never cancels a Slurm job.

## Handoff

On a requested transfer, finish pending writes, pause and verify the old
heartbeat for every affected key, record evidence and the last cursor, then
run `monitor_control handoff "$NEXT_SESSION"`. This invalidates the old token
and reserves the next claim for that session. The recipient claims with a
fresh private file, reads the plan, state, approvals and receipts, reconciles
scheduler and heartbeat IDs, then resumes only the requested monitoring.
No fresh submit or extra permission follows from ownership.

If a controller crashed, reconcile its child processes, callbacks, jobs,
receipts and any pending operation first. Only after explicit takeover and
confirmed quiescence use `recover "$SESSION" "$GENERATION" --confirmed-quiescent`
instead of claim, with the exact observed generation and a new token file.
The old token is fenced out. If uncertain, remain a reader.
