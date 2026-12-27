# Discover

Start from an observation, question, design goal or emerging conjecture. Keep the user's own idea visible. Match the depth to the request. A brainstorming turn can end with one promising mechanism and its main uncertainty.

## Establish the boundary

- **Observation.** State what was observed, against which baseline, and under which conditions. Separate the prediction and the proposed explanation. Check the measurement, correctness and comparability before building a story around a difference.
- **Design.** State what should improve, the constraints that must hold and the strongest available alternative. Ask which apparent constraint could be relaxed. Derive a candidate change and a failure case from the answer.
- **Prior knowledge.** For a claim about the field, check primary sources and implementations, including neighboring terminology and disconfirming work. Compare the closest method, assumptions, baseline and evaluation. Report search scope and limits. If access is missing, leave novelty unassessed.

An established explanation can resolve the question. Use [Learn](discovery-learning.md) to explain it. Conflicting evidence calls for a comparison of assumptions. A gap in available evidence supports a scoped question, never a blanket claim that nobody has done it.

## Generate an idea when none exists yet

Start with a concrete failure of the strongest known approach. Identify what must stay true and which assumption the baseline quietly makes. Relax one assumption, reverse a decision or transfer a mechanism from another setting. Explain where the analogy fails. Prefer a few genuinely different candidates over minor parameter tweaks. Select one by expected benefit, cost and the ease of finding out why it might fail.

For a theoretical question, state the conjecture and quantifiers. Look for the smallest counterexample or boundary case. Identify the missing lemma, then prove it or flag it as open. Finite examples can refute a universal claim, but passing them cannot prove it over an unbounded domain.

## Turn Why into a test

1. **Explain the contrast.** Use [Why](but-why.md) to isolate the difference that needs explaining. Keep a proposed mechanism provisional. Include a credible rival such as an ordinary baseline, artifact or confound. Avoid manufacturing opposition to a settled fact.
2. **Predict before testing.** Identify one change under which the explanations predict different outcomes. State the expected direction for each, what would weaken the favored account and when the test would be inconclusive. If both predict the same result, redesign the comparison.
3. **Make the comparison fair.** Pick the smallest informative test or counterexample. Hold relevant inputs, correctness criteria and budgets fixed. Note what varies, what is measured and how noise or leakage will be handled. A new design needs a strong baseline and an ablation of the proposed mechanism.
4. **Verify and update.** Follow [Verification](verification.md). Run requested, authorized checks when feasible. Distinguish a proposed test from a completed one. Report failures and null results. Compare evidence with predictions, revise the model, and state the remaining uncertainty. A win over one baseline rarely establishes a necessary mechanism.

If the user lacks one prerequisite, explain that concept using the same variables or trace, then return to the comparison. If the user asks for pushback on a contested position, use [sparring](intellectual-sparring.md). Preserve open questions separately from findings when saving work.

## Example — a kernel moves fewer bytes and runs slower

Treat both numbers as reports until checked. Match device, problem size, precision, outputs, warm-up, synchronization and timing scope. Confirm whether “bytes” means estimated accesses or measured traffic. Repeat runs to estimate variation.

Suppose end-to-end latency rose while measured traffic fell. Extra setup time and slower kernel execution are competing explanations. Measure the same inputs with and without setup in the timing window, and compare device execution time separately.

- If only the end-to-end measurement regresses, investigate setup and synchronization.
- If device execution also regresses, setup alone is insufficient. Use counters and controlled variants to isolate a candidate mechanism. A correlated counter alone cannot establish cause.
- If the difference falls within noise, leave the regression unresolved.

These are predictions for an illustrative case. No benchmark has run.
