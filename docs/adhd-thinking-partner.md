# ADHD Thinking Partner

Part of [sean-skills](../README.md).

Use **Learn** to understand an existing result and **Discover** to investigate an unexplained observation or invent a better approach. Both use **Why** to expose the mechanism and **Verification** to check the premise and the predictions. Describe the problem in ordinary language or pick a starting point.

## A conversation can go both ways

| You say | What happens |
| --- | --- |
| “Walk me through this kernel.” | Learn traces one input and explains the constraint behind a design choice. |
| “It moves fewer bytes but runs slower. Why?” | Check the claims and measurement conditions first. If investigation is wanted, Discover compares possible causes. |
| “I don't know what timing scope means.” | Learn explains which parts of the operation the timer includes using the same example. |
| “How would we tell?” | Discover returns to the original comparison and predicts what changes if setup is timed separately. |
| “We found an existing explanation.” | Verify that its assumptions fit. Explain what it resolves and what is still open. |

The user can ask for a complete account, a section at a time, one practice challenge or a direct verdict. A shortcut does not commit the rest of the conversation to one pace. During practice the assistant waits for one answer. During explanation it supplies the missing step directly.

## Entry points

| Starting point | Guide | Typical result |
| --- | --- | --- |
| [adhd-thinking-partner](../skills/adhd-thinking-partner/) `learn` or [ooh-whats-that](../skills/ooh-whats-that/) | [Learn](../skills/adhd-thinking-partner/references/discovery-learning.md) | Worked example, co-reading or practice |
| `adhd-thinking-partner discover` | [Discover](../skills/adhd-thinking-partner/references/discover.md) | Rival predictions, a proposed design or a bounded finding |
| `understand` or [what-did-i-build](../skills/what-did-i-build/) | [System understanding](../skills/adhd-thinking-partner/references/system-understanding.md) | Real trace, reconstruction or requested assessment |
| `why` or [why-tho](../skills/why-tho/) | [Why](../skills/adhd-thinking-partner/references/but-why.md) | A reason, its basis and its limits |
| `verify` or [am-i-making-this-up](../skills/am-i-making-this-up/) | [Verification](../skills/adhd-thinking-partner/references/verification.md) | A verdict calibrated to evidence |
| `debate` / `spar` or [come-at-me](../skills/come-at-me/) | [Sparring](../skills/adhd-thinking-partner/references/intellectual-sparring.md) | The strongest objection to a position and what survives |
| `park` / `resume` | [Obsidian memory](../skills/adhd-thinking-partner/references/obsidian-memory.md) | Retrieve a question or save an authorized checkpoint |

All five shortcuts are explicit entry points and require the main skill alongside them. Only the Obsidian integration needs a vault. Without one, a checkpoint can stay in chat.

## Pairing with global instructions

The skill works best alongside a short "Thinking Partnership Protocol" in your
global agent instructions (`~/.claude/CLAUDE.md`, `~/.codex/AGENTS.md`,
`GEMINI.md`). The protocol sets the everyday defaults (bottom line first for
direct questions, one or two sentences per paragraph, one question at a time)
and routes learning, investigation, sparring and verification requests to this skill.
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
/adhd-thinking-partner discover how to distinguish setup costs from device time
/ooh-whats-that how a KV cache makes decoding faster
/come-at-me "RAG is obsolete once context windows reach 10M tokens"
/am-i-making-this-up my explanation of why this training run diverged
/what-did-i-build the request lifecycle in this repo
/why-tho attention divides by √d_k
```

In plugin installs, the commands carry the plugin namespace, for example
`/adhd-thinking-partner:come-at-me`.
