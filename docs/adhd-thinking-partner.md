# ADHD Thinking Partner

Part of [sean-skills](../README.md).

ADHD Thinking Partner helps an agent think *with* you instead of handing you
answers. It reasons from first principles, keeps you in the loop with one
question at a time, and paces work around meaningful milestones rather than
timers. It was written for an ADHD brain: short paragraphs, concrete problems
before theory, and a place to park tangents so they stop pulling at you.

## Skills

| Skill | How it starts | What it does |
| --- | --- | --- |
| [`adhd-thinking-partner`](../skills/adhd-thinking-partner/) | Automatically, from intent, or `/adhd-thinking-partner <mode> <topic>` | Routes to one of six playbooks and loads only that one |
| [`ooh-whats-that`](../skills/ooh-whats-that/) | `/ooh-whats-that <topic>` only | Discovery Learning: derive the idea from a concrete problem, one question at a time |
| [`come-at-me`](../skills/come-at-me/) | `/come-at-me <thesis>` only | Intellectual Sparring: argue the strongest case against a position you hold |
| [`am-i-making-this-up`](../skills/am-i-making-this-up/) | `/am-i-making-this-up <claim>` only | Verification: audit a claim or mental model, lead with a verdict and evidence provenance |
| [`what-did-i-build`](../skills/what-did-i-build/) | `/what-did-i-build <system>` only | System Understanding: `v0-evolve` → Critique triad → Oral defense against the real code |
| [`why-tho`](../skills/why-tho/) | `/why-tho <fact or design choice>` only | But Why: follow one "but why?" down its reasons to bedrock, then return to where you were |

The five shortcuts set `disable-model-invocation`, so they run
only when you type them. Each is a shortcut into one `adhd-thinking-partner`
playbook and needs `adhd-thinking-partner` installed beside it.

## Playbooks

| Mode | Playbook | Loop |
| --- | --- | --- |
| `learn` | [discovery-learning.md](../skills/adhd-thinking-partner/references/discovery-learning.md) | Context → Curiosity → Exploration → Connection → Insight → Verification |
| `debate` | [intellectual-sparring.md](../skills/adhd-thinking-partner/references/intellectual-sparring.md) | Steelman, expose assumptions, concede on evidence |
| `verify` | [verification.md](../skills/adhd-thinking-partner/references/verification.md) | Premises, logic, evidence, biases → calibrated verdict |
| `understand` | [system-understanding.md](../skills/adhd-thinking-partner/references/system-understanding.md) | `v0-evolve` (one failure at a time) → Critique triad → Oral defense |
| `why` | [but-why.md](../skills/adhd-thinking-partner/references/but-why.md) | Push → Why-Chain → Bedrock → Pop, each reason labeled by kind and basis |
| `park` / `resume` | [obsidian-memory.md](../skills/adhd-thinking-partner/references/obsidian-memory.md) | Find related vault notes, park tangents under `## TO-DO:` in today's daily note |

### Which mode?

Pick by what you are holding when you start:

| You have | You say | Mode | You leave with |
| --- | --- | --- | --- |
| Nothing yet | "Teach me X." | `learn` | A mental model you built |
| One fact you were just told | "But why is it so?" | `why` | The chain of reasons under it, then back to where you were |
| A position | "I think X. Push back." | `spar` | A sharper position: what survived, what changed |
| A claim | "Is X true?" | `verify` | A verdict with its evidence |
| A real system | "Do I actually get this?" | `understand` | Tested understanding, gaps named |

`spar` needs a position with a real other side. If evidence can settle the
question, use `verify`; if you are only curious why something is so, use
`why`. `why` usually starts in the middle of `learn` or `understand` and
hands control back when it reaches bedrock.

The Obsidian playbook assumes an Obsidian vault with the Daily Task Panel and
Tasks plugins. Without a vault, the other five modes work unchanged.

## Pairing with global instructions

The skill works best alongside a short "Thinking Partnership Protocol" in your
global agent instructions (`~/.claude/CLAUDE.md`, `~/.codex/AGENTS.md`,
`GEMINI.md`). The protocol sets the everyday defaults (bottom line first for
direct questions, one or two sentences per paragraph, one question at a time)
and routes learning, sparring and verification requests to this skill.
Copy it from [global-instructions-example.md](global-instructions-example.md).

## Install

```bash
npx skills@latest add SeanYHan888/sean-skills --skill adhd-thinking-partner ooh-whats-that come-at-me am-i-making-this-up what-did-i-build why-tho
```

Or as a Claude Code plugin:

```text
/plugin marketplace add SeanYHan888/sean-skills
/plugin install adhd-thinking-partner@sean-skills
```

## Usage

```text
/ooh-whats-that how a KV cache makes decoding faster
/come-at-me "RAG is obsolete once context windows reach 10M tokens"
/am-i-making-this-up my explanation of why this training run diverged
/what-did-i-build the request lifecycle in this repo
/why-tho attention divides by √d_k
```

In plugin installs, the commands carry the plugin namespace, for example
`/adhd-thinking-partner:come-at-me`.
