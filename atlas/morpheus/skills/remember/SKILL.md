---
name: remember
description: Propose one fact, rule or preference to org memory as a small pull request on a tier repo. Use when the user says "remember this for every project", "add this to org memory", or "propose this to org memory".
---

# Remember - propose one topic to a tier

One job: turn one fact the user gave in this session into a pull request on a tier. You never
write its `base` branch; a human merges or rejects the PR.

This is a one-stage workspace, so this file is its contract. It uses the `dream` skill's scripts
and references: `$DREAM` is the `dream` folder beside this one, whether installed as a skill or
opened in Atlas. Run scripts with `uv run`, or `python3` (3.11+).

## Inputs

- Working (this run): the fact, in the user's words from this session; the tier, from the user.
- Reference (every run): `$DREAM/references/CONVENTIONS.md`, and the tier's `$DIR/INDEX.md`.

Do NOT load: other sessions, or dream's stage contracts.

## Process

1. **Pick the tier.** Ask unless the user said. Read it with
   `uv run "$DREAM/scripts/filter.py" --tier "$TIER" --show` and take `$REPO`, `$BASE` and
   `$DIR`. `$DIR` is the tier's folder (`$REPO`, or its prefix folder); write only there. If
   there is no config or no such tier, run `$DREAM/setup/CONTEXT.md` first. If the content could
   be read by someone the tier is not meant for, say so and stop.
2. **Branch** from a fresh `origin/$BASE`:
   `uv run "$DREAM/scripts/branch.py" --tier "$TIER" --kind remember --slug <short-slug>`.
   It prints the branch, `remember/<short-slug>`. If it stops, because the clone has uncommitted
   changes or the branch exists, tell the user what it said and stop.
3. **Write one topic.** Never edit the tier's `morpheus.toml`. Read `$DIR/INDEX.md` first. If a
   page already covers the topic, edit it. Otherwise add one page in the folder `CONVENTIONS.md`
   names, with frontmatter `name`, `description`, `type`, and the one line that links it from
   `INDEX.md` or a project page. Write it for a new agent: the rule, then **Why:** and
   **How to apply:**. No secrets.
4. **Commit:** `git -C "$REPO" add -A -- "$DIR" && git -C "$REPO" commit -m "remember: <title>"`.
5. **Open the PR** with a body saying what changed, why, and where it came from (this session,
   in the user's words):
   `uv run "$DREAM/scripts/open_pr.py" --tier "$TIER" --title "remember: <title>" --body <body file>`.
   It refuses, before pushing, a title or commit that doesn't start with `remember:` and a change
   outside `$DIR`; fix the branch and run it again.

## Outputs

- One commit on a `remember/` branch in `$REPO`, and its PR. Give the user the link.

## Check

Before the commit, `uv run "$DREAM/scripts/check.py" "$DIR" --root "$REPO"` prints `ok`. After
it, a person reviews the PR.
