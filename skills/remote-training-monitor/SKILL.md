---
name: remote-training-monitor
description: Plan and coordinate monitoring of long-running training, evaluation, and compute jobs. Use for watching jobs until they finish, a board of every run in a project, approval-gated pipelines, or authorized recovery; route one-shot job checks to Watchdog.
license: MIT
metadata:
  compatibility: Requires the five remote training skills, Python 3.9+, POSIX flock and shell access. Monitoring also requires background-process or scheduler support.
---

# Remote Training Monitor

Route requests using the table below. The complete collection includes the
four sibling skills: Preflight, Watchdog, Phase Gate, and Watch and Fix. If a required
companion is missing, report the missing path and the collection install command:
`npx skills@latest add SeanYHan888/sean-skills --skill remote-training-monitor remote-job-preflight remote-job-watchdog remote-job-phase-gate remote-job-watch-and-fix`.

Keep routine updates to one or two lines with job, change, progress and
next action. Stay quiet on unchanged polls unless asked. Use REPORT_FORMAT.md
for terminal, decision, failure, recovery and detailed reports. Read the
state vocabulary in CONTROL_CONTRACT.md once. Load authority details for
gates, recovery or ambiguity. Read state.schema.json when preparing a write.

## Single writer, multiple readers

First resolve this skill directory through symlinks (including Magpie) before
looking up sibling skills. Follow `COORDINATION.md` before any monitoring or
target write, including a scheduled wake. The same rules apply when called
through a companion skill. Default to reader. Check unresolved events on monitor start, resume and handoff.
One project controller holds
the writer token across Claude Code, Codex and OpenCode. Use controller.py
for all new plan writes, state, History, heartbeat actions and launches.
Reader routes never write. Leave pre-existing jobs, plans and waiters on
their original contract. Do not retrofit active workflows.

For Slurm read `SLURM.md` and the platform row in `HARNESSES.md` during
planning, approval and launch. Design
dependencies within authorized launches. Reconcile every pre-submitted
child on observation. A dependency never replaces Phase Gate.

## New training attempts

Read `../remote-job-preflight/SKILL.md` when drafting a new training launch.
Bind its readiness checks to the project adapter and Monitoring Contract.
For offline-v1 use the checkout's `docs/training-adapter.md`. Preserve existing
plans, attempts, waiters and approvals. Observing a job never authorizes launch.

## Routing

| Request / verb | Action and references |
| --- | --- |
| One-shot job check | Use `../remote-job-watchdog/SKILL.md` for one observation; no plan, state or heartbeat. Answer briefly with MONITOR `off (one-shot)`. |
| `board`, or `status` with no key | Run `python3 <this skill dir>/scripts/board.py <project-dir>`, render in memory, include `## Planned elsewhere` from the project adapter's `planned_source` when one exists (`BOARD_FORMAT.md`), and show the board. Show cached receipt coverage and unhandled wakes first. No target observation. |
| `status <key>` | Validate and read `.remote-monitor/<key>/state.json`; report it as a cached update (`REPORT_FORMAT.md`, "status"). No target observation or scheduler call. |
| `controller` / `handoff` | Read owner with `who`. Only transfer a managed controller on an explicit request using `COORDINATION.md`. |
| `plan` | Read `PLAN_FORMAT.md` and the matching section of `ADAPTERS.md`; read or write `.remote-monitor/adapter.md`; discover, write and present the plan with run state `PLANNED` and monitor `OFF (draft)`. Stop before launching or scheduling. |
| `start` / watch until done | Read `PLAN_FORMAT.md`, `HARNESSES.md` and `../remote-job-watchdog/SKILL.md`. Reuse an existing plan or create one; apply its approval rule; observe; arm one heartbeat (a completion wake where the harness supports one, an interval timer otherwise); report. Keep one plan and state per key. Apply the platform's grouping rules. |
| `iterate <key>` | For a shared timer read the platform row in `HARNESSES.md` first. Follow Watchdog's Iteration, including the state validation, the no-op guard and the plan reload before observation. Never re-plan or add a heartbeat; arm a waiter only as Iteration allows. |
| `approve <key> <phase or revision>` | Read the plan and `../remote-job-phase-gate/SKILL.md`; record matching user approval. Continue an approved pending start or phase launch, then resume the same heartbeat. |
| `stop <key>` | Set the monitor `OFF (stopped)`, detach this key and pause only an unused heartbeat (`HARNESSES.md`), acknowledge in one line. The job is untouched. |
| `wake <key>` / `sleep <key>` | `INTERVAL` heartbeats only: update the requested cadence on the existing heartbeat under the grouping rules in `HARNESSES.md`. Nothing else changes. A `COMPLETION` heartbeat has no cadence: say so in one line and offer `iterate <key>` for an observation now. |

A missing plan or state for a keyed command is a concise diagnostic naming the
expected path and execution directory. A state file the validator rejects is
reported with its first problems and ends the route before any observation.
Only an explicit `start` may establish or resume a monitor, including
continuation of that start after approval. Read references only for the chosen
route; reuse material already loaded.

"Monitor while I'm away" means `start`; for an existing monitor it reuses that
monitor. Without a stated cadence, `start` uses `COMPLETION` where the harness
supports it: the agent is woken when the job starts and when it ends, not on a
timer. An explicit request for periodic check-ins ("every 30 minutes", hourly,
sleep) selects `INTERVAL` at that cadence. Absence alone does not request
`SLEEP`. "What is running" or "where are we" means `board`.

## Policy composition

Watchdog owns observation and the single heartbeat. Add
`../remote-job-phase-gate/SKILL.md` for multiple phases or a launch action.
Add `../remote-job-watch-and-fix/SKILL.md` when the plan authorizes
`auto_low_risk`; read `RISK_POLICY.md` before a repair. Recovery applies only to
the current approved phase and returns control before the next phase gate.

Ambiguous recovery intent uses `observe_only`. The plan records authorized
actions, resource limits and stopping conditions; discovering a failure does
not expand that authority.

## Completion

A one-shot check ends with an evidence-backed report. `board` ends with the
rendered board. Only the writer may cache the board. `plan` ends with the written plan and unresolved discovery
gaps. `start` ends only after the plan and approval requirements are satisfied
and the heartbeat is verified and recorded, or a concrete scheduling or
approval blocker is reported. An iteration records its observation in
`state.json` and one History line on change, reports material changes, and either
leaves the monitor `WATCHING`, transfers to authorized recovery, or sets it
`WAITING` or `OFF` with the reason.
