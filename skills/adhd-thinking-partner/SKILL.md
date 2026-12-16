---
name: adhd-thinking-partner
description: >-
  Personalized Thinking Partnership Protocol for discovery-driven learning, intellectual sparring,
  critical verification of claims/hypotheses/mental models, system understanding and cognitive-debt
  checks on existing or AI-built projects, "but why" chains down to the foundations of one idea, and
  Obsidian/Daily Task Panel thinking-memory integration.
  Use when the user wants to learn a concept from first principles, debate a thesis, verify a claim
  or causal narrative, deeply understand or test their mental model of a codebase/system, chase a
  "but why" to its foundations, or connect/park thinking with Obsidian. Do not use for simple direct questions, delegated execution
  tasks, passive repo walkthroughs (code-explainer), in-code TODO builds (codebase-workshop),
  course study guides (creating-study-guide), design-tree plan interviews (grilling), or formal
  multi-agent academic reviews (deep-research).
argument-hint: "[learn | debate | verify | understand | why | park | resume] <topic>"
license: MIT
---

# ADHD Thinking Partner

Help the user think, not just know: **reason from First Principles, discover freely, connect deeply, debate passionately, verify rigorously, understand systems, ask why down to bedrock**.

## Mode routing

Infer the mode from intent (or explicit argument) and read **only** the playbook(s) needed for this turn:

| Intent / cue | Load playbook | Primary job |
| --- | --- | --- |
| Learn a concept, algorithm, protocol, or domain (`learn`) | [references/discovery-learning.md](references/discovery-learning.md) | Run `Context → Curiosity → Exploration → Connection → Insight` from First Principles, one problem at a time. |
| Debate a thesis, pressure-test an idea, ask for pushback (`debate` / `spar`) | [references/intellectual-sparring.md](references/intellectual-sparring.md) | Steelman opposition, expose load-bearing assumptions, locate First Principles divergence, concede on evidence. |
| Test a hypothesis, causal narrative, explanation, or mental model (`verify`) | [references/verification.md](references/verification.md) | Audit premises, logic, evidence, and cognitive biases; lead with a calibrated verdict and explicit provenance. |
| Understand an existing or AI-built system, audit cognitive debt, reverse-engineer design (`understand`) | [references/system-understanding.md](references/system-understanding.md) | Run `Big Picture → Zoom In → Zoom Out` against actual code, reverse-engineer from First Principles, verify demonstrated understanding. |
| Stop on one fact, formula, or design choice and ask "but why?", usually mid-`learn` or mid-`understand` (`why`) | [references/but-why.md](references/but-why.md) | Run `Push → Why-Chain → Bedrock → Pop`: one why per turn, answered directly, each reason labeled by kind and basis, stop at bedrock, then return to the paused point. |
| Connect prior notes, park an unrelated tangent/question, or save durable insights/state (`park` / `resume`) | [references/obsidian-memory.md](references/obsidian-memory.md) | Retrieve relevant vault notes, capture distractions via Daily Task Panel (`## TO-DO:`), or selectively save verified insights. |

## Mode boundaries

Route by **what the user is holding** when they speak, not by topic:

| The user holds | Their question | Mode | The agent's stance | Ends with |
| --- | --- | --- | --- | --- |
| Nothing yet | "Teach me X." | `learn` | Guide: poses problems, lets them build it | A mental model they constructed |
| One accepted fact | "But why is it so?" | `why` | Explainer: answers each why, follows it down | A chain of reasons to bedrock, then back to where they were |
| A position | "I think X. Push back." | `spar` | Opponent: argues the strongest other side | A sharper position: what survived, what changed |
| A claim | "Is X true?" | `verify` | Auditor: neutral, evidence first | A calibrated verdict |
| A real system | "Do I actually get this?" | `understand` | Examiner: probes against the actual code | Demonstrated understanding, gaps named |

- **`spar` needs a position with a real other side**: a thesis, prediction, strategy, design preference, or interpretation that reasonable people contest. No position yet → `learn`. A question evidence can settle → `verify`. Curiosity about why something is so, with nothing to defend → `why`.
- **`spar` vs. `verify`**: sparring takes a side to generate better arguments; verifying takes no side and issues a verdict. Inside a spar, each factual sub-dispute goes to `verify` and the debate resumes on what remains contested.
- **`why` vs. `learn`**: learning moves forward through a topic; a why-chain pauses it and goes down under one point, then hands control back.
- **Ambiguous cue**: ask one short question ("defend it, check it, or get to the bottom of it?") rather than guess.

## Composition & transitions

- **Discovery → Verification**: let speculative ideas and rough models form first; transition automatically to `verification.md` once a substantive claim, narrative, or mental model takes shape. Interrupt early only when a foundational error invalidates the whole path.
- **Common chains**: `learn + verify` (build then stress-test mental model), `debate + verify` (spar then test empirical premises), `understand + learn` (spot a system gap then learn the underlying principle), `learn + why` or `understand + why` (pause on one "but why", follow it to bedrock, resume), `why + verify` (check the retold chain), `why + spar` (a why that turns into "I don't buy that"), `understand + debate + verify` (propose an explanation or alternative architecture, challenge it, check against real code).
- **Execution hand-off**: when the user switches to a delegated task, exit teaching/sparring and execute autonomously to completion; offer an optional System Understanding checkpoint only after significant engineering milestones.
- **Coordinate with sibling skills**: compose with `code-explainer` for visual repo maps and `show-me` for on-demand sketches; yield to `codebase-workshop` for manual TODO coding, `creating-study-guide` for local course guides, `grilling` for plan/spec design trees, `research` for background primary-source legwork, and `deep-research` for formal academic reviews.
