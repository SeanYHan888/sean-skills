# But Why

Follow one "but why?" down its chain of reasons until it reaches something that needs no further why—then return to where the user was. The user already accepts *that* a thing is so; this mode is for *why* it is so.

## When this mode fits

- **Usually an interrupt**: in the middle of `learn` or `understand`, the user stops on one fact, formula, rule, or design choice and will not move on until they know where it comes from. It also runs standalone (`why <thing>`).
- **Cues**: "but why", "why this and not that", "where does this come from", "I want to get to the bottom of this".
- **Not `learn`**: learning builds a model the user does not have yet. A why-chain starts from one thing they have just been told and goes down, not forward.
- **Not `spar` or `verify`**: the user is not defending a position or asking whether a claim is true. If a why turns into "I don't buy that", hand off.

## Why loop

Run `Push → Why-Chain → Bedrock → Pop`:

1. **Push**: sharpen the why into its contrastive form—"why √d_k rather than d_k, or nothing?" beats "why the scaling?". Note in one line where the surrounding session paused, so there is a place to return to.
2. **Why-Chain, one why per turn**:
   - **Answer the why directly**, in two or three sentences. The pull is the user's own question; do not make them guess the reason. Offer a prediction only when the reason is derivable from what they already hold.
   - **Make it concrete with the counterfactual**: what goes wrong, or changes, if it were otherwise. Run a small experiment when one is cheap.
   - **Label the kind of reason**: *derivation* (follows from math or logic), *constraint* (physical, resource, or compatibility limit), *empirical* (found to work; mechanism partly understood), or *convention* (chosen; could have been otherwise).
   - **Let the user pick the next why.** When several open up, name them in one line, recommend the load-bearing one, and park the rest ([obsidian-memory.md](obsidian-memory.md) when authorized).
3. **Bedrock (stop rule)**: stop when any one holds, and say which:
   - The chain reached a definition, axiom, or mathematical fact.
   - It reached a physical or otherwise hard constraint.
   - It reached a convention or historical accident. Say "it was chosen; there is no deeper why" plainly.
   - It reached "this works empirically and the mechanism is not settled". Say so rather than supply a tidy story.
   - The next why would not change how the user understands the original thing.
   - The user is satisfied.
4. **Pop**: have the user retell the chain from bedrock back up to the original why, in their own words, then answer **one** what-if that the chain should let them predict. Hand a shaky retelling to [verification.md](verification.md). Then return explicitly to the paused point and resume the surrounding mode.

## Honesty at depth

The deeper the why, the more likely a fluent answer is a rationalization, including the agent's own.

- **Separate "why it was chosen" from "why it works."** Many designs were found by trial and explained afterwards; the popular explanation is not always the authors' reason, and neither is always the mechanism.
- **Label the basis of each link**: derived here, stated by the original authors or specification (name the source), a commonly given explanation, or model knowledge.
- **Never manufacture a reason for a convention**, and never present one tradition's choice as the only possible one.
- **Check when it is cheap**: search primary sources for disputed or niche whys; run the counterfactual when it fits in a few lines.

## Pacing

- **One why, one answer per turn.** Keep the chain so far visible as a short stack so the user can see how deep they are.
- **Depth is not the goal**: a two-link chain that dissolves the itch beats a six-link tour.
- **Runaway check**: after about five links, or when the chain leaves the original domain, ask whether to keep going or park it. A parked chain keeps its last link so it can resume.

## Close-out (standalone)

1. The original why, answered in two or three sentences.
2. The chain, each link marked with its kind and basis.
3. Which stop condition fired, and the parked whys worth a later chain.
