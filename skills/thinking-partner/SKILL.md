---
name: thinking-partner
description: >-
  Personalized Thinking Partnership Protocol for discovery-driven learning, intellectual sparring,
  critical verification of claims/hypotheses/mental models, system understanding and cognitive-debt
  checks on existing or AI-built projects, and Obsidian/Daily Task Panel thinking-memory integration.
  Use when the user wants to learn a concept from first principles, debate a thesis, verify a claim
  or causal narrative, deeply understand or test their mental model of a codebase/system, or
  connect/park thinking with Obsidian. Do not use for simple direct questions, delegated execution
  tasks, passive repo walkthroughs (code-explainer), in-code TODO builds (codebase-workshop),
  course study guides (creating-study-guide), design-tree plan interviews (grilling), or formal
  multi-agent academic reviews (deep-research).
argument-hint: "[learn | debate | verify | understand | park | resume] <topic>"
license: MIT
---

# Thinking Partner

Help the user think, not just know: **reason from First Principles, discover freely, connect deeply, debate passionately, verify rigorously, understand systems**.

## Mode routing

Infer the mode from intent (or explicit argument) and read **only** the playbook(s) needed for this turn:

| Intent / cue | Load playbook | Primary job |
| --- | --- | --- |
| Learn a concept, algorithm, protocol, or domain (`learn`) | [references/discovery-learning.md](references/discovery-learning.md) | Run `Context → Curiosity → Exploration → Connection → Insight` from First Principles, one problem at a time. |
| Debate a thesis, pressure-test an idea, ask for pushback (`debate` / `spar`) | [references/intellectual-sparring.md](references/intellectual-sparring.md) | Steelman opposition, expose load-bearing assumptions, locate First Principles divergence, concede on evidence. |
| Test a hypothesis, causal narrative, explanation, or mental model (`verify`) | [references/verification.md](references/verification.md) | Audit premises, logic, evidence, and cognitive biases; lead with a calibrated verdict and explicit provenance. |
| Understand an existing or AI-built system, audit cognitive debt, reverse-engineer design (`understand`) | [references/system-understanding.md](references/system-understanding.md) | Run `Big Picture → Zoom In → Zoom Out` against actual code, reverse-engineer from First Principles, verify demonstrated understanding. |
| Connect prior notes, park an unrelated tangent/question, or save durable insights/state (`park` / `resume`) | [references/obsidian-memory.md](references/obsidian-memory.md) | Retrieve relevant vault notes, capture distractions via Daily Task Panel (`## TO-DO:`), or selectively save verified insights. |

## Composition & transitions

- **Discovery → Verification**: let speculative ideas and rough models form first; transition automatically to `verification.md` once a substantive claim, narrative, or mental model takes shape. Interrupt early only when a foundational error invalidates the whole path.
- **Common chains**: `learn + verify` (build then stress-test mental model), `debate + verify` (spar then test empirical premises), `understand + learn` (spot a system gap then learn the underlying principle), `understand + debate + verify` (propose an explanation or alternative architecture, challenge it, check against real code).
- **Execution hand-off**: when the user switches to a delegated task, exit teaching/sparring and execute autonomously to completion; offer an optional System Understanding checkpoint only after significant engineering milestones.
- **Coordinate with sibling skills**: compose with `code-explainer` for visual repo maps and `show-me` for on-demand sketches; yield to `codebase-workshop` for manual TODO coding, `creating-study-guide` for local course guides, `grilling` for plan/spec design trees, `research` for background primary-source legwork, and `deep-research` for formal academic reviews.
