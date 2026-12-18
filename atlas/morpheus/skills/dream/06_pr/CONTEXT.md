# 06_pr - open the pull request

One job: put the branch in front of a human reviewer.

## Inputs

- Working (this run): `changes.md` from the work stage before this one (`$WORK/05_write/`,
  `$WORK/ingest/` or `$WORK/lint/`), `$WORK/01_setup/tier.md`, and for a dream or an ingest
  `$WORK/02_filter/manifest.json`

Do NOT load: the sessions, notes or proposals.

## Process

1. If `changes.md` lists no commits, say so, delete the branch, and stop.
2. Write `pr.md` from `changes.md`. Leave out the counts: `--manifest` starts the body with them.
   ```markdown
   ## Changes
   ### 1. <title>  (commit <short sha>)
   - What: <one line>
   - Why: <one line>
   - Evidence: <n> of <N> sessions. `<session id>`: "<excerpt, two lines at most>"; ...
     (an ingest: the notes behind it; a lint: what showed it)
   - Checked: <commands run, for a removal or a fix>

   ## Questions
   - <conflicts you did not settle>
   ```
   An ingest also lists the notes left out and why.
3. Open it. The title starts with the kind: `dream: $TIER, <date>`, `ingest: <what the notes
   are>`, or `lint: $TIER, <date>`.
   ```bash
   uv run "$SKILL/scripts/open_pr.py" --tier "$TIER" --title "<title>" \
     --body "$WORK/06_pr/pr.md" --manifest "$WORK/02_filter/manifest.json"   # no --manifest for a lint
   ```
   Before it pushes, `open_pr.py` refuses a title or commit subject that doesn't start with the
   kind, and a branch that changes a file outside `$DIR`. If it refuses, fix the branch (`git
   commit --amend`, or move the change into `$DIR`) and run it again.
4. Tell the user the link and the top three changes. Leave `$WORK` in place as the run's record;
   the user removes it.

## Outputs

- `pr.md`, `link.md` (the command's output) -> `$WORK/06_pr/`

## Check

A person: the PR review. Write `check.md`: `pass` once `open_pr.py` exits 0. Merging is theirs.
