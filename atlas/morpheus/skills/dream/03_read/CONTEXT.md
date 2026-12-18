# 03_read - read every filtered file into notes

One job: read all of it once, and keep notes that hold what later stages need.

## Inputs

- Working (this run): `$WORK/02_filter/sessions/*.md`, `$WORK/02_filter/memory/*`,
  `$WORK/02_filter/manifest.json`
- Reference (every run): the tier's `INDEX.md`, and the frontmatter of every page:
  `grep -E '^(name|description|type):' -r "$DIR" --include='*.md'`

Do NOT load: anything outside `$WORK/02_filter`, and the tier's page bodies (they come in 04).

## Process

1. Count the sessions in `manifest.json`.
2. Read every session and memory file. After each, append 2 to 5 lines to `notes.md`: the
   session id, the topic, what was taught or corrected. The notes are your memory when the
   context fills up.
3. Look for:
   - **Teaching:** the user corrects an agent, states a preference, or explains how things fit
     together. The user's own words weigh most.
   - **Repeats:** the same correction or question across sessions or projects.
   - **Drift:** a tier page that a session shows to be wrong or out of date.
   - **Scratch worth sharing:** a fact in one tool's scratch memory that other projects need.
4. Note when the only evidence is tool output, not something the user said or did.

## Outputs

- `notes.md` -> `$WORK/03_read/`

## Check

Every session id in `manifest.json` appears in `notes.md`. Write `check.md`: `pass`, or
`fail: missing <ids>`.
