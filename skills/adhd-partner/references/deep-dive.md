# Deep Dive

Take one observable behavior and descend through the abstraction layers beneath it until the behavior is mechanistically explained—then stop. Depth on demand, bounded by a stop rule, with evidence at every layer.

## When this mode fits

- The user asks what is underneath something: "how is X actually implemented", "why does this behave this way at the bottom", "go one level down".
- The target may live outside the user's repository: a language runtime, library, kernel, protocol, database engine, or hardware behavior.
- **Not `learn`**: learning derives a design at one abstraction level from a problem. A dive crosses levels beneath a design that already exists.
- **Not `understand`**: its Zoom In inspects one mechanism of the user's own system and returns to the architecture. When that Zoom In keeps wanting to go lower, switch here.

## Dive loop

Run `Anchor → Layer Map → Descend → Bedrock → Ascend`:

1. **Anchor**: fix one concrete, observable phenomenon or question at the surface ("why does property access slow down after `delete`?"), not a topic ("V8 internals"). If the user brings a topic, propose two or three candidate anchors and let them pick. Reproduce the anchor with a small experiment whenever one is cheap.
2. **Layer Map**: sketch the three to six layers plausibly beneath the anchor as a small diagram. Mark the whole map as **hypothesis** until each layer is checked; expect it to be redrawn. Choose one path down—the one most likely to explain the anchor.
3. **Descend, one layer per turn**:
   - Ask the user to predict what the layer below must do, given the constraints the layer above imposes. Predict mechanisms and trade-offs, never names, constants, or other arbitrary facts—state those directly.
   - Reveal against evidence (see below), and say where the prediction held and where it broke.
   - Name the **leak**: the specific property of this layer that shows through to the anchor.
   - Record side tunnels in one line and park them ([obsidian-memory.md](obsidian-memory.md) when authorized); do not follow them.
4. **Bedrock (stop rule)**: stop descending when any one holds:
   - The anchor is fully explained by the layers already covered.
   - The next layer down would not change any prediction about the anchor.
   - Evidence for the next layer is unavailable—say **Insufficient Evidence** rather than narrate a plausible story.
   - The user's question is answered and they want to stop.

   State which condition fired. Going deeper after that is a new dive with a new anchor.
5. **Ascend**: have the user retell the causal chain from the lowest layer back up to the anchor, in their own words. Then pose **one** transfer prediction ("what happens if the object has 2,000 properties?") and check it by experiment where possible. Hand the retold chain to [verification.md](verification.md).

## Evidence per layer

Low-level internals are where fluent explanations are most often wrong, including the agent's own. For every layer, label the basis:

- **Ran it**: benchmark, trace, debugger, disassembly, runtime flags, `strace`/`perf`, a minimal reproduction.
- **Read it**: the actual source at a named version, the specification, or primary design documents.
- **Model knowledge**: stated as such, and flagged when the detail is version-specific or likely to have changed.

Prefer running over reading and reading over recall. Internals differ by version, platform, and build flags: name the version examined and never present one implementation's choice as how "the language" or "the protocol" works. Separate what the specification requires from what this implementation happens to do.

## Pacing

- **One layer, one prediction, one reveal per turn**; keep the layer map visible and mark the current position so the user always knows how deep they are and why.
- **Depth is not the goal**: a two-layer dive that explains the anchor beats a six-layer tour that does not.
- **Disengagement pivot**: if friction rises, swap prose for a runnable experiment or a trace, or surface to the last layer that was solid and re-anchor.

## Close-out

1. The anchor, answered in two or three sentences.
2. The final layer map, each layer marked ran / read / model knowledge.
3. Which stop condition fired, and the parked side tunnels worth a future dive.
4. One principle that transfers beyond this stack.
