# principles

The 24 engineering principles from [pstack](https://github.com/cursor/plugins/tree/main/pstack)
by [Lauren Tan](https://github.com/poteto), one skill each, kept here so I can edit them in one
place. pstack's guide to them is
[Steer with principle names](https://github.com/cursor/plugins/blob/main/pstack/docs/guide/08-principles.md).

Each skill keeps pstack's directory and `name:` (`skills/principle-<slug>/SKILL.md`), so skills
that link `../principle-<slug>/SKILL.md`, such as pstack's `poteto-mode`, resolve to these.

## Source

Copied from [cursor/plugins](https://github.com/cursor/plugins) at commit
[`4d5593ed`](https://github.com/cursor/plugins/tree/4d5593ed7f5d978ab643800443aad3d8c131d289/pstack/skills)
(pstack 0.15.49), under its MIT licence, kept verbatim in [LICENSE](LICENSE).
[backnotprop/pstack](https://github.com/backnotprop/pstack) mirrors the same text for `npx skills`.

The edits are mine. pstack's authors have not reviewed them.

## Differences from upstream

Upstream later cut the main rule out of five skills, leaving text that no longer stands on
its own ([#571](https://github.com/cursor/plugins/pull/571),
[#634](https://github.com/cursor/plugins/pull/634)). Those five are back to pstack's text
from just before the cut:

- Encode Lessons in Structure, Exhaust the Design Space, Guard the Context Window, Laziness
  Protocol: as at `08bd59b3^`.
- Migrate Callers Then Delete Legacy APIs: as at `99743e9c^`.

Twelve skills carry my own edits on top of that:

- Laziness Protocol: fewer concepts first, then the smaller diff.
- Foundational Thinking: design first, then execute in long stretches; discount build time.
- Subtract Before You Add: complexity only when it adds robustness; explicit beats implicit.
- Minimize Reader Load: "simplify" means fewer variants, with steps for unifying diverging
  parts; concise docs.
- Model the Domain: don't unify things that only look alike.
- Experience First, Exhaust the Design Space: show a design as a visual prototype or dummy
  outputs, not a text plan.
- Prove It Works: agent-written docs, tests and reports are not evidence; a check proves
  itself.
- Fix Root Causes: fail fast, with a log line that says why.
- Guard the Context Window: build the full context, then hand out briefs that carry it.
- Never Block on the Human: stop only at a security or permission boundary.
- Encode Lessons in Structure: enforce boundaries with hooks or deny rules; lessons become
  roles and skills.

The other eleven are pstack's text unchanged.
