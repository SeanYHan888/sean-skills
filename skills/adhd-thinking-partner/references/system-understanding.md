# System Understanding & Cognitive Debt Management

Assess, reconstruct, and deepen understanding of real systems—especially AI-built projects. Keep **implementation verification** (tests/runtime pass) separate from **understanding verification** (the user can explain *why* the design holds and predict how it fails), and focus on high-leverage architecture, invariants, data/control flow, security/concurrency boundaries, and failure modes over line-by-line trivia.

## Workflow: `v0-evolve` → Critique Triad → Oral Defense

Inspect actual repository code, configs, and tests first so every step is empirically grounded. Follow the cross-mode invariants in `SKILL.md` (**one-fault-per-turn ≤15 lines**, **Critique triad**, **≤8-line blank escape valve**, **Feynman-first notes**).

1. **Start at Dumb v0 (2–3 lines)**: State the plain business goal and the simplest naive baseline (e.g., "1 LLM + 1 database") so the user derives each layer instead of memorizing a finished blueprint.
2. **Evolve one failure at a time (`v0-evolve`)**:
   - Present **one** concrete failure, attack, or constraint that breaks the current version, and ask how the user would patch *only* that failure.
   - Apply the **Critique triad** (`What holds / Where it breaks / Tighten`) against real code, separating necessary invariants from incidental choices, and attach the system's real component name *after* the patch lands.
   - When the user says they are blank or asks to be taught directly, trigger the **≤8-line blank escape valve** and advance.
   - When the user skips a check and moves to the next topic, stay in `v0-evolve` on the new topic and mark the skipped piece **Unassessed** for close-out.
3. **Zoom In (on demand)**: Inspect a specific code path, config, or trace when one mechanism needs empirical proof. When the user stops on a single choice and asks "but why?", run [but-why.md](but-why.md) and return here.
4. **Zoom Out**: Once the failure chain has reconstructed the real system, show one compact `Failure → Patch → Real Component` map and highlight principles that transfer across projects.
5. **Oral Defense Close-Out**:
   - Ask for a closed-book retelling from the failure spine (in the user's own plain words).
   - Probe weak or skipped links with 1–2 concrete counterfactual/attack questions ([verification.md](verification.md)).
   - If saving Q&A or notes, apply **Feynman-first notes**.
   - End with an honest understanding-state scorecard naming the top 1–2 cognitive-debt gaps.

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
