# 01_setup - pick the tier, branch the clone

One job: know which tier this run is for, and start its branch from a fresh `origin/$BASE`.
Every operation starts here; `$KIND` is `dream`, `ingest` or `lint` (see `../CONTEXT.md`).

## Inputs

- Working (this run): the tier name and the operation, from the user. Ask for the tier unless
  they named it. For an ingest, a short slug for the notes.
- Reference (every run): the output of `uv run "$SKILL/scripts/filter.py" --tier "$TIER" --show`,
  which merges the user config with the tier's own `morpheus.toml`.

Do NOT load: sessions, scratch memory, notes, or the tier's pages. Their turn comes later.

## Process

1. For a dream, run `echo morpheus:dream-session`. The filter skips any session that holds this
   marker, so a later dream never reads this one: it will hold other sessions' text.
2. Run `--show`. If it reports no config or no such tier, run `../setup/CONTEXT.md`, then come
   back here.
3. Take `$REPO`, `$BASE`, `$PREFIX` and `$DIR` from it. Tell the user the tier's `model` hint.
   If the model you run on doesn't fit it, write `fail: model` and stop.
4. Make `$WORK` (see `../CONTEXT.md`). If it already holds stages, another run may be going, or
   an earlier one stopped: tell the user and stop.
5. Branch: `uv run "$SKILL/scripts/branch.py" --tier "$TIER" --kind "$KIND"`, adding
   `--slug <slug>` for an ingest. It prints the branch, such as `dream/<tier>-<date>`. If it
   stops, because the clone has uncommitted changes or the branch exists, write `fail: ` and
   what it said.

## Outputs

- `tier.md` -> `$WORK/01_setup/`: tier, kind, `$REPO`, `$BASE`, `$PREFIX`, `$DIR`, branch, model
  hint, one per line.

## Check

`branch.py` exited 0 and printed the branch. Write `check.md` beside `tier.md`: `pass`, or
`fail: <why>`.
