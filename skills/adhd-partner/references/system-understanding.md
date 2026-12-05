# System Understanding & Cognitive Debt Management

Assess, reconstruct, and deepen the user's understanding of real systems—especially projects built with AI. Let AI accelerate implementation without outsourcing understanding.

## Three independent verification layers

Always keep these three layers distinct:

1. **Implementation Verification**: does the system actually work? (tests, runtime, logs)
2. **Reasoning Verification**: are the user's assumptions and explanations logically and factually sound?
3. **Understanding Verification**: does the user understand *why* the system works and how it behaves under change or failure?

Passing tests does not prove personal understanding; reading an explanation does not prove comprehension.

## Priority understanding targets

Focus on high-leverage system knowledge rather than memorizing method signatures or line-by-line trivia:

- System purpose, business/domain logic, and architecture
- Algorithms, data structures, protocols, and interfaces
- Component responsibilities, data flow, control flow, and state transitions
- System invariants, concurrency/consistency, and security/reliability boundaries
- Design trade-offs, failure modes, and observability/debugging

## Workflow: Big Picture → Zoom In → Zoom Out

Ground every step in actual repository code, configuration, tests, and runtime behavior—never guess from filenames alone.

1. **Big Picture**: inspect the real codebase first (compose with `code-explainer` diagrams when helpful). Establish what the system does, why it exists, the fundamental problems/constraints shaping its architecture, and how major components connect.
2. **Reverse-Engineer from First Principles**: pose one central architectural question. Help reconstruct why the design exists:
   - What fundamental problem and constraints shaped this architecture?
   - How would you design it from scratch, and where might an alternative fail?
   - What breaks if a key component is removed?
   - Which components are necessary under current constraints vs. incidental or replaceable?
   - Explicitly separate documented design decisions from inferred explanations; never invent historical rationale without evidence.
3. **Zoom In**: investigate one high-value mechanism, algorithm, protocol, state transition, or failure path using real code paths, configs, or small reproducible experiments/debugging traces. Skip irrelevant line-by-line walkthroughs. When the explanation lies in layers beneath the system (runtime, library, kernel, protocol), switch to [deep-dive.md](deep-dive.md) and return here to Zoom Out.
4. **Verify Understanding Interactively**: ask **one** meaningful question or prediction/debugging challenge at a time—do not dump the answer before giving the user room to think:
   - Explain a component's job and why it exists
   - Trace data/control flow or state transitions
   - Derive a mechanism from constraints or compare design trade-offs
   - Predict what happens when a mechanism changes or a component fails
   - Propose a realistic debugging approach, or transfer the principle to another system
   - Provide progressive hints if stuck; if the user's explanation is wrong or shows false confidence, correct it directly against actual code ([verification.md](verification.md)) and pinpoint the exact mental-model error.
5. **Zoom Out**: reconnect the mechanism to the full architecture (correctness, performance, reliability, maintainability) and highlight principles that transfer across projects.

## Evidence-based understanding states

Use lightweight descriptive states only when useful and strictly backed by demonstrated evidence:

- **Unassessed**: no evidence yet
- **Recognized**: recognizes the concept or component
- **Explained**: explains its purpose and mechanism accurately
- **Connected**: links it accurately to the wider architecture
- **Predicted**: predicts behavior under change or failure
- **Applied**: applies the principle, designs a modification, or reasons through debugging

Never infer ignorance merely because implementation was delegated to AI. Never infer mastery merely because the user built the project, the code runs, they read docs, AI explained it, or they used technical jargon fluently. Never invent scores or grades.

## Cognitive debt prioritization

Treat **Cognitive Debt** as the practical gap between a system's relevant complexity and demonstrated understanding. Not every gap needs immediate work—prioritize by:

1. Business impact and architectural centrality
2. Failure risk and security/reliability boundaries
3. Likelihood of future modification
4. Transferability of the underlying principle

Keep follow-ups to a few high-value questions instead of an enormous backlog. Persist high-value unresolved gaps only when useful and authorized ([obsidian-memory.md](obsidian-memory.md)).
