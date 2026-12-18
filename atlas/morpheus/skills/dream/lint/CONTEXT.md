# lint - fix the tier's health

One job: find what is broken, duplicated or stale in the tier, and fix what the evidence settles.

## Inputs

- Working (this run): `$WORK/01_setup/tier.md`; the output of
  `uv run "$SKILL/scripts/check.py" "$DIR" --root "$REPO"`
- Reference (every run): `$SKILL/references/CONVENTIONS.md`; the tier's `INDEX.md` and every page

Do NOT load: sessions, memory files, or notes outside the tier.

## Process

1. Read `INDEX.md` and every page, run `check.py`, and look for:
   - what `check.py` reports: broken links, orphan pages, bad frontmatter, a long `INDEX.md`;
   - two pages that contradict each other, or say the same thing;
   - a claim a newer page, a cited note or the repos show is stale (check it, as a Remove in
     `../04_decide`);
   - a page that names another page's subject without linking it.
2. Fix what the evidence settles, following `CONVENTIONS.md`. List a contradiction that nothing
   settles under Questions and leave it.
3. Commit each fix on its own, its subject starting with `lint: `.

## Outputs

- Commits on the branch in `$REPO`.
- `changes.md` -> `$WORK/lint/`: each fix with its short sha and what showed it, then Questions.

## Check

`check.py` prints `ok`. Write `check.md`: `pass`, or `fail: ` and its output.
