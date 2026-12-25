# sean-skills

[![skills.sh](https://skills.sh/b/SeanYHan888/sean-skills)](https://skills.sh/SeanYHan888/sean-skills)

Agent skills by Sean Han for Claude Code, Codex and other agents that read
the [Agent Skills](https://agentskills.io) format. Each group installs
on its own.

## ADHD Thinking Partner

A first-principles thinking partner, paced for ADHD-style attention: one
question at a time, concrete problems before theory, milestones instead of
timers. [Full guide →](docs/adhd-thinking-partner.md) ·
[Global instructions to pair it with →](docs/global-instructions-example.md)

| Skill | What it does |
| --- | --- |
| [`adhd-thinking-partner`](skills/adhd-thinking-partner/) | Routes to learn, debate, verify, understand, why or park/resume and loads one playbook |
| [`ooh-whats-that`](skills/ooh-whats-that/) | `/ooh-whats-that <topic>`: derive a concept from first principles |
| [`come-at-me`](skills/come-at-me/) | `/come-at-me <thesis>`: get the strongest case against a position you hold |
| [`am-i-making-this-up`](skills/am-i-making-this-up/) | `/am-i-making-this-up <claim>`: audit a claim or mental model with a verdict |
| [`what-did-i-build`](skills/what-did-i-build/) | `/what-did-i-build <system>`: build and test your model of a codebase |
| [`why-tho`](skills/why-tho/) | `/why-tho <fact or design choice>`: chase one "but why?" down to its foundations |

## Remote Training Monitor

Plan, observe, gate and safely recover long-running remote training and batch
jobs on Slurm, Kubernetes, Docker, systemd and more.
[Full guide →](docs/remote-training-monitor.md)

| Skill | What it does |
| --- | --- |
| [`remote-training-monitor`](skills/remote-training-monitor/) | Router: writes the Run Plan and composes the four below |
| [`remote-job-preflight`](skills/remote-job-preflight/) | Checks launch readiness and first-step evidence |
| [`remote-job-watchdog`](skills/remote-job-watchdog/) | Read-only observation and completion reports |
| [`remote-job-phase-gate`](skills/remote-job-phase-gate/) | Launches the next phase only after matching approval |
| [`remote-job-watch-and-fix`](skills/remote-job-watch-and-fix/) | Bounded low-risk recovery |

## Install

Pick one method per group. Installing a group both ways gives Claude Code
duplicate skills.

### skills.sh (Claude Code, Codex and other agents)

```bash
npx skills@latest add SeanYHan888/sean-skills --skill adhd-thinking-partner ooh-whats-that come-at-me am-i-making-this-up what-did-i-build why-tho
```

```bash
npx skills@latest add SeanYHan888/sean-skills --skill remote-training-monitor remote-job-preflight remote-job-watchdog remote-job-phase-gate remote-job-watch-and-fix
```

Install a group whole: the five shortcuts need
`adhd-thinking-partner`, and the remote-training router needs its four
companions. `npx skills update` pulls newer versions.

### Claude Code plugin

```text
/plugin marketplace add SeanYHan888/sean-skills
/plugin install adhd-thinking-partner@sean-skills
/plugin install remote-training-monitor@sean-skills
```

### From source

Clone the repository and link the directories you want from `skills/` into
your agent's skill directory (`~/.claude/skills`, `~/.agents/skills`).

## Repository layout

```text
sean-skills/
├── .claude-plugin/marketplace.json  # Claude Code marketplace: one plugin per group
├── skills.sh.json                   # skills.sh page grouping
├── skills/                          # One directory per skill
├── docs/                            # Group guides and remote-training ADRs
├── evals/                           # Remote-training behavioral scenarios
├── tests/                           # Remote-training script tests
├── scripts/validate-release.sh      # Local and CI release checks
├── CHANGELOG.md
└── RELEASING.md
```

## Validation

`bash scripts/validate-release.sh` validates every skill against the Agent
Skills schema, checks discovery and the plugin marketplace, and runs the
tests.

## License

[MIT](LICENSE)
