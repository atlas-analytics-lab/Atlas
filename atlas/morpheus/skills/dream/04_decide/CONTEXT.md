# 04_decide - turn notes into proposals

One job: decide what to add, change or remove, each with evidence a reviewer can check.

## Inputs

- Working (this run): `$WORK/03_read/notes.md`, `$WORK/02_filter/manifest.json` (for N)
- Reference (every run): the tier pages a proposal touches, read in full

Do NOT load: the sessions again, unless a proposal needs one quote checked.

## Process

Propose a change only when:

- **Add:** the point appeared in at least 2 sessions, or the user stated it once as a rule.
  It crosses projects or has no repo of its own; one repo's detail belongs in that repo's docs.
- **Change:** a session shows the page is wrong. Say what showed it.
- **Remove:** you checked that it is stale (`test -e <path>`, `grep -r <name>` in the repos the
  session used) and say what you ran. Age alone is not evidence.
- **Conflict:** two sessions disagree and nothing settles it. Don't pick a side: list it under
  Questions and change nothing.

Count prevalence as distinct sessions (`n of N`), and distinct projects when it matters. A
proposal whose only evidence is tool output gets `[unconfirmed]` in its title.

## Outputs

- `proposals.md` -> `$WORK/04_decide/`: one section per proposal (kind, page, what, why,
  evidence with session ids and excerpts of two lines at most, commands checked), then
  Questions.

## Check

Each Add has 2 or more sessions or a stated rule; each Change says what showed it; each Remove
names a command run. Write `check.md`: `pass`, or `fail: <which>`. If there is nothing to
propose, write `fail: nothing to propose`, delete the branch, and tell the user.
