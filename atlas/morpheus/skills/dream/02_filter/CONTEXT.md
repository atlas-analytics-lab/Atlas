# 02_filter - copy what the run may read

One job: copy the allowed sessions and memory files (a dream), or the notes the user named (an
ingest), into `$WORK`, before you read any of it.

## Inputs

- Working (this run): `$WORK/01_setup/tier.md`; for an ingest, the note paths the user named,
  from the repo's root, outside `$DIR`.

Do NOT load: the configured source paths, or the notes in the clone. The filter is what keeps
excluded data away from you.

## Process

A dream:

```bash
uv run "$SKILL/scripts/filter.py" --tier "$TIER" --out "$WORK/02_filter"
```

An ingest copies the notes from `origin/$BASE`, under the same paths, and drops any that match a
deny pattern:

```bash
uv run "$SKILL/scripts/filter.py" --tier "$TIER" --out "$WORK/02_filter" --notes <path> [<path> ...]
```

If it says the folder is not empty, another run may be going: stop and tell the user.

## Outputs

- `sessions/*.md`, `memory/*`, `manifest.json` -> `$WORK/02_filter/` (a dream)
- `notes/...`, `manifest.json` -> `$WORK/02_filter/` (an ingest)

## Check

The command exits 0. Write `check.md`: `pass`, then the counts it printed.
