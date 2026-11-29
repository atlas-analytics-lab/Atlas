---
name: principle-minimize-reader-load
description: "Apply when reviewing or shaping code that's hard to trace, when asked to simplify, or when similar parts have drifted apart. Count layers between question and answer, and hidden state in the reader's head; collapse one-caller wrappers and shrink mutable scope."
disable-model-invocation: true
---

# Minimize Reader Load

Reader load is the work a reader must do to understand code. It has two independent axes: layers to trace between the question and the answer, and hidden or mutable state to hold in their head. Guard both.

- Collapse layers that only forward: wrappers with one caller, adapters with no second implementation, pass-through methods. Inline them.
- Shrink state scope: returns over mutations, locals over fields, fields over module state, module state over globals. Derive instead of sync.
- Name an invariant once at the boundary, not in every consumer.
- Keep docs and comments concise and useful to a reader of the code. Long paragraphs bloat context.

Simplifying means fewer slightly different concepts, not fewer lines. Ask how many variants a reader has to keep in their head. When similar parts diverge:

1. List each difference and label it essential (the domain requires it) or incidental (history, copy-paste drift, naming).
2. Make the incidental differences identical: same names, same structure, same order.
3. Give the essential differences one named extension point, used the same way everywhere.

If that extension point needs per-caller flags, the parts only looked alike. Keep them separate ([Model the Domain](../principle-model-the-domain/SKILL.md)).

The test: can a new reader answer "where does X come from?" and "what can change X?" in under 30 seconds? If not, cut layers or cut state.
