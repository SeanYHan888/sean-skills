# Learn how a system works

Use `understand` to explain, reconstruct or assess real behavior. Inspect the relevant code, configuration, tests and traces when available. Label illustrative behavior when the implementation is unavailable. Focus on the mechanism the user needs.

## Start with one real decision

State the purpose and trace one input through the system. Show who acts, what information changes and how that affects the next decision. Introduce component names and syntax where they matter. When asked for intuition first, use plain language or an analogy and explain its limit.

For example, a model can emit a file-read request. A host program must actually execute it and pass the result back. Without that step, a well-formed request provides no evidence the file was read. Follow the actual success and failure paths before generalizing.

- **Explain.** Walk the path yourself. Use [Why](but-why.md) to show what breaks if a decision is omitted. Check the account against the implementation.
- **Reconstruct.** Start at the last understood mechanism or a minimal v0. Present one failure at a time. Invite one prediction or patch, then wait. Compare it with observed behavior. Give the missing premise directly when the user is stuck. A short failure → fix → real component map can close the exercise.
- **Assess.** Use oral defense when requested. Ask for a plain-language retelling or a prediction under one change. Name only demonstrated strengths and specific gaps. Leave skipped checks unassessed. Avoid treating an assistant-written summary as proof the user understood.

## Follow the evidence

Use [Verification](verification.md) to separate a passing test from demonstrated understanding. Useful evidence can include recognizing, explaining, connecting, predicting or applying a mechanism. Avoid invented scores. Prioritize high-impact gaps involving invariants, data flow, concurrency, safety or likely modifications.

For a missing prerequisite, use [Learn](discovery-learning.md) and return to this decision. If a reproducible difference remains unexplained or the user wants to invent a better design, take the trace, baseline and question into [Discover](discover.md).
