# Conventions for a tier

A tier is a wiki that agents keep and humans review: what crosses projects (people's preferences
and style, how projects relate, domains with no repo of their own). A project's detail stays in
that project's repo.

A tier is a whole repo, or one folder of a larger repo, such as a notes vault (the tier's
`prefix`). Paths below are from the tier's folder. The rest of the repo is the tier's sources:
notes a human wrote, which agents read and never change.

A tier can also be self-contained: `self_contained = true` in its `morpheus.toml`. Then nothing in
it links to a file outside its folder, so the folder can be a repo of its own, such as the one
folder of a notes vault that is kept in git. Notes outside may link in.

## Layout

```
INDEX.md               loaded into every session; short
morpheus.toml          the tier's rules for dream: deny patterns, model hint, INDEX line limit
projects/<name>.md     one page per project: what it is, how it relates to the others, where its repo is
topics/<topic>.md      a preference, rule or fact that crosses projects
domains/<name>/*.md    optional: a subject with several pages and no repo
<area>/AGENTS.md       optional: a project area, kept by its own rules
```

Each level links to the next: `INDEX.md` links project and topic pages; a project page links
topic pages and the project's own `AGENTS.md`. Every page must be reachable from `INDEX.md`.

A folder of the tier with its own `AGENTS.md` is a project area, such as a study domain of lesson
notes and query-built hub pages. Its `AGENTS.md` says how to keep it and must be reachable from
`INDEX.md`; the area's other pages need no frontmatter and need not be reachable. Their links
must still resolve, by the rules below.

## INDEX.md

- At most 60 lines (`index_max_lines` in `morpheus.toml` changes it). Tools load it whole into
  every session.
- One line per link, saying when to open the page, not what it says.
- No frontmatter.

## Pages

Plain markdown, readable by any tool: no tool-specific syntax such as `@imports`. Every page
but `INDEX.md` and a root `README.md` starts with frontmatter:

```markdown
---
name: Commit style
description: How commits and pull requests are shaped across our repos
type: feedback
---
One pull request does one thing.

**Why:** reviewers merge or reject a PR whole.

**How to apply:** open a refactor as its own PR and stack the change on it.

Sources: [[notes/Engineering handbook]]
```

| `type` | For |
|---|---|
| `user` | who the people are and how they like to work |
| `feedback` | a rule learned from a correction: the rule, then **Why:** and **How to apply:** |
| `project` | a project page, or a fact about how projects relate |
| `reference` | a fact to look up: a command, an address, a process |

Write each page for a new agent. Leave out history, session ids and how the fact was learned;
those belong in the PR that added it. Never put a secret in a page.

## Links

Link pages with relative markdown links (`[Release process](../topics/release-process.md)`) or
wikilinks (`[[release-process]]`, `[[topics/release-process|Release process]]`). A wikilink
resolves as Obsidian resolves it: a path from the repo's root, else a file whose path ends
with the link's.

Every link must resolve. A page that rests on notes in the repo ends with a `Sources:` line that
links each note by its path from the repo's root. A link out of the tier is allowed; `check.py`
reports it when the note it names doesn't exist.

In a self-contained tier, a link must resolve inside the tier's folder: a relative link that
leaves it is reported whether or not its target exists, and a wikilink resolves only to a file in
the tier, even where Obsidian would find one of that name elsewhere in the vault. Links to the web
(`https:`, `mailto:`) are fine. A `Sources:` line names each note by its path in code
(`` `notes/Reading list` ``), not by a link.

## Changes

Only through pull requests, reviewed by a human. An agent's PR is one kind, and its title and
every commit's subject start with it:

| Kind | What it does | Made by |
|---|---|---|
| `dream:` | proposes what the tier should learn, fix or forget from recent agent sessions | `dream` |
| `ingest:` | folds notes from the repo into the pages, citing them | `dream`, asked to ingest |
| `lint:` | fixes the tier's health: contradictions, stale claims, orphans, missing links | `dream`, asked to lint |
| `remember:` | adds one fact, rule or preference from a session | `remember` |

A PR on a tier that is a folder changes files only in that folder. Git history is the tier's
log: `git log -- <prefix>` lists every change, and each PR says where it came from.

Before opening a PR, run `uv run skills/dream/scripts/check.py <tier folder> --root <repo>`
(leave out `--root` when the tier is the whole repo; a self-contained tier ignores it). `open_pr.py` refuses a PR whose title,
commits or files break these rules.
