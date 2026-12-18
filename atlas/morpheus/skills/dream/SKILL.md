---
name: dream
description: Review recent agent sessions and scratch memory for one org-memory tier, and propose changes to that tier as a pull request with evidence and counts; also ingest named notes into the tier, or lint it. Use when the user says "dream", "run dream for <tier>", "ingest <notes> into <tier>", "lint <tier>", or asks to consolidate what agents learned into org memory.
---

# Dream

You propose changes to an org-memory tier as one pull request. There are three operations, each
its own PR: **dream** proposes what the tier should learn, fix or forget from recent agent
sessions; **ingest** folds notes the user names into the pages; **lint** fixes the tier's health.
You never change the tier's `base` branch. A human reviews the PR; that review is the only gate,
so every change carries evidence they can check.

This folder is the whole tool: an ICM workspace you reach either as an installed skill or from
Atlas's `AGENTS.md`. Call this folder `$SKILL`. Nothing here reaches outside it.

Read `CONTEXT.md` next. It says where a run's files go, which stages each operation runs, and
which stage is next.
