# ADHD Partner

Part of [sean-skills](../README.md).

ADHD Partner helps an agent think *with* you instead of handing you
answers. It reasons from first principles, keeps you in the loop with one
question at a time, and paces work around meaningful milestones rather than
timers. It was written for an ADHD brain: short paragraphs, concrete problems
before theory, and a place to park tangents so they stop pulling at you.

## Skills

| Skill | How it starts | What it does |
| --- | --- | --- |
| [`adhd-partner`](../skills/adhd-partner/) | Automatically, from intent, or `/adhd-partner <mode> <topic>` | Routes to one of six playbooks and loads only that one |
| [`adhd-learn`](../skills/adhd-learn/) | `/adhd-learn <topic>` only | Discovery Learning: derive the idea from a concrete problem, one question at a time |
| [`adhd-spar`](../skills/adhd-spar/) | `/adhd-spar <thesis>` only | Intellectual Sparring: steelman the other side, find load-bearing assumptions |
| [`adhd-verify`](../skills/adhd-verify/) | `/adhd-verify <claim>` only | Verification: audit a claim or mental model, lead with a verdict and evidence provenance |
| [`adhd-understand`](../skills/adhd-understand/) | `/adhd-understand <system>` only | System Understanding: Big Picture → Zoom In → Zoom Out against the real code |
| [`adhd-dive`](../skills/adhd-dive/) | `/adhd-dive <behavior>` only | Deep Dive: descend layer by layer beneath one behavior until it is explained, then stop |

The five `adhd-*` shortcuts set `disable-model-invocation`, so they run
only when you type them. Each is a shortcut into one `adhd-partner`
playbook and needs `adhd-partner` installed beside it.

## Playbooks

| Mode | Playbook | Loop |
| --- | --- | --- |
| `learn` | [discovery-learning.md](../skills/adhd-partner/references/discovery-learning.md) | Context → Curiosity → Exploration → Connection → Insight → Verification |
| `debate` | [intellectual-sparring.md](../skills/adhd-partner/references/intellectual-sparring.md) | Steelman, expose assumptions, concede on evidence |
| `verify` | [verification.md](../skills/adhd-partner/references/verification.md) | Premises, logic, evidence, biases → calibrated verdict |
| `understand` | [system-understanding.md](../skills/adhd-partner/references/system-understanding.md) | Big Picture → Zoom In → Zoom Out, then check your explanation |
| `dive` | [deep-dive.md](../skills/adhd-partner/references/deep-dive.md) | Anchor → Layer Map → Descend → Bedrock → Ascend, evidence labeled per layer |
| `park` / `resume` | [obsidian-memory.md](../skills/adhd-partner/references/obsidian-memory.md) | Find related vault notes, park tangents under `## TO-DO:` in today's daily note |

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
npx skills@latest add SeanYHan888/sean-skills --skill adhd-partner adhd-learn adhd-spar adhd-verify adhd-understand adhd-dive
```

Or as a Claude Code plugin:

```text
/plugin marketplace add SeanYHan888/sean-skills
/plugin install adhd-partner@sean-skills
```

## Usage

```text
/adhd-learn how a KV cache makes decoding faster
/adhd-spar "RAG is obsolete once context windows reach 10M tokens"
/adhd-verify my explanation of why this training run diverged
/adhd-understand the request lifecycle in this repo
/adhd-dive why property access slows down after delete in V8
```

In plugin installs, the commands carry the plugin namespace, for example
`/adhd-partner:adhd-spar`.
