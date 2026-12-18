# 05_write - write the pages

One job: make each proposal a commit on the branch.

## Inputs

- Working (this run): `$WORK/04_decide/proposals.md`, `$WORK/01_setup/tier.md`
- Reference (every run): `$SKILL/references/CONVENTIONS.md`

Do NOT load: notes or sessions. Everything a page needs is in the proposal.

## Process

1. For each proposal, edit the tier following `CONVENTIONS.md`. In short:
   - Pages carry frontmatter `name`, `description`, `type` (`user`, `feedback`, `project`,
     `reference`). For `feedback` and `project`, the rule, then **Why:** and **How to apply:**.
   - Every page is linked from `INDEX.md` or a page it links. `INDEX.md` stays short: one line
     per link, saying when to open it. Edit an existing page before you add one.
   - In a folder with its own `AGENTS.md` (a project area), follow that file's rules.
   - In a self-contained tier (`self_contained = true` in its `morpheus.toml`), link nothing
     outside `$DIR`.
   - Change files only under `$DIR`.
2. Write each page as it should read for a new agent: no session ids, no history. Those go in
   the PR body.
3. Never copy a secret, token, password or private key into a page, even as evidence.
4. Commit each proposal on its own, its subject starting with `dream: `, so the reviewer can drop
   one by reverting it.

## Outputs

- Commits on the branch in `$REPO`.
- `changes.md` -> `$WORK/05_write/`: each proposal as in `proposals.md`, with its commit's short
  sha, then the Questions.

## Check

`uv run "$SKILL/scripts/check.py" "$DIR" --root "$REPO"` prints `ok`. Write `check.md`: `pass`,
or `fail: ` and its output.
