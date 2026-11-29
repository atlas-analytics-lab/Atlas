---
name: principle-laziness-protocol
description: "Apply when refactoring, evaluating diff size, or tempted to add abstractions, layers, or signal threading. Bias toward deletion and the change that leaves the fewest concepts, then the smallest diff."
disable-model-invocation: true
---

# Laziness Protocol

Aim for the most result with the fewest concepts, then the least code.

- **Prefer deletion.** When asked to refactor or improve, look for removals before additions.
- **Maintain a flat call hierarchy.** Avoid deep call chains. A rich interface that hides substantial work is not a deep call chain. If answering a question requires tracing through more than 3 files or layers, flatten it.
- **Consolidate decisions.** Do not repeat the same choice in several places. Put it behind one source of truth and pass the result as a simple flag.
- **Fewer concepts, then the smaller diff.** Make the smallest change that solves the problem, measured first by the concepts a reader must hold (variants, special cases, names for the same thing) and only then by lines. Removing a variant is worth a larger diff. When two changes leave the same number of concepts, the smaller diff wins. Fewer lines beat "elegant" boilerplate, but never at the cost of one more concept.
- **Question the threading.** If a task asks you to pass a new signal through types, schemas, pipelines, or similar layers, stop and look for a more direct path.
- **Sweat the small leaks.** Remove tiny pass-throughs, representation leaks, and duplicated choices before they spread. Small leaks compound into permanent coordination costs.

**The test:** If a human developer would find the code exhausting to maintain, it is a bad solution.
