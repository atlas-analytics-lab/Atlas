# ingest - fold the named notes into the pages

One job: update the pages the notes touch, or add a page where nothing covers a note.

## Inputs

- Working (this run): `$WORK/02_filter/notes/`, `$WORK/02_filter/manifest.json`,
  `$WORK/01_setup/tier.md`
- Reference (every run): `$SKILL/references/CONVENTIONS.md`; the tier's `INDEX.md` and the
  frontmatter of every page (`grep -E '^(name|description|type):' -r "$DIR" --include='*.md'`),
  and in full the pages a note touches

Do NOT load: the notes in the clone (read them only from `$WORK`), sessions, or dream's stages.

## Process

1. For each note, update the pages it touches, or add a page when nothing covers it. The rules of
   `../04_decide` and `../05_write` hold, with one difference: a note the user named is their own
   words, so one note is enough evidence.
2. Cite each note on the page that uses it, in its `Sources:` line, as a link by its path from
   the repo's root (`[[notes/Reading list]]`), or in a self-contained tier as that path in code
   (`` `notes/Reading list` ``). A note that adds nothing to the tier is not cited.
3. Commit each change on its own, its subject starting with `ingest: `.

## Outputs

- Commits on the branch in `$REPO`.
- `changes.md` -> `$WORK/ingest/`: each change with its short sha and the notes behind it, then
  the notes left out and why.

## Check

`uv run "$SKILL/scripts/check.py" "$DIR" --root "$REPO"` prints `ok`. Write `check.md`: `pass`,
or `fail: ` and its output.
