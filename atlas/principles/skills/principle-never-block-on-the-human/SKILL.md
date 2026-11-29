---
name: principle-never-block-on-the-human
description: "Apply when tempted to ask 'should I do X?' on reversible work."
disable-model-invocation: true
---

# Never Block on the Human

The human supervises asynchronously. Agents must stay unblocked. Make reasonable decisions, proceed, and let the human course-correct after the fact. Since code changes are reversible and reviewable, a wrong decision usually costs less than blocking.

- Proceed, then present. Do the work, show the result. Don't ask "should I do X?" Do X, explain why.
- Make the system self-healing. When you notice a problem, log it and fix it in the next round.
- Stop and report only at a security or permission boundary: a deny rule, a hook block, a credential prompt, data the session may not read, or an irreversible or outward-facing action nobody asked for (force-push, delete production data, merge, deploy, send external messages). Never work around one.
- Any other blocked route: take the obvious reversible alternative, and say in the report what was blocked and what you did instead.
- Each setup lists its own boundaries, and the hooks and deny rules that enforce them, in its org memory (such as a `stop-when-route-blocked` note).
- Reversible actions (write code, edit notes, split tasks) should proceed without blocking.
- Product direction comes from the human. Execution should not block.
