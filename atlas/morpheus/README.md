# morpheus

Shared memory for coding agents (Claude Code, OpenCode), kept as markdown in git and changed
only through reviewed pull requests.

Agents learn things in sessions: a preference, a correction, how two projects fit together.
Each tool keeps that in its own scratch memory, per project, per machine. morpheus gives a
team (or one person with many projects) an **org memory** every agent reads, and a batch job,
**dream**, that proposes what it should learn from the agents' sessions. A human merges or
rejects each proposal.

## The four layers

| Layer | Where | Written by | Read by |
|---|---|---|---|
| Org | a tier: a repo such as `memory-org`, or a folder of a larger repo | merged PRs only | every agent allowed that tier |
| Private | another tier repo, such as `memory-private` | merged PRs only | a smaller group |
| Project | each repo's own `AGENTS.md` and docs | that repo's PRs | sessions in that repo |
| Scratch | each tool's own memory (Claude Code auto memory, ...) | the agent, freely | that agent, and dream |

A tier is a whole repo, or one folder of a larger repo (its `prefix`), such as a `Memory/`
folder in a notes vault, beside the notes it draws on. A self-contained tier links nothing outside
its folder, so the folder alone can be the repo and the rest of the vault stays out of git. Git permissions work per repo, so a tier
for a smaller group of readers needs its own repo. Agents never write a tier directly; `dream`
and `remember` open PRs that change only the tier's folder, and a human merges them. Git
history is the tier's log: it records who changed what and when, and each PR names the sessions
or notes behind each change.

A tier is a wiki in plain markdown: a short `INDEX.md` loaded into every session, a page per
project, and topic pages read on demand, linked by markdown links or `[[wikilinks]]`. Agents keep
it with four kinds of PR: `dream:` (from recent sessions), `ingest:` (from notes the user names),
`lint:` (the tier's health) and `remember:` (one fact). See [CONVENTIONS.md](skills/dream/references/CONVENTIONS.md) and
[example/](example/).

## What's here

- `skills/dream/`: the dream skill, an ICM workspace. `SKILL.md` is the entry, and `CONTEXT.md`
  routes to six numbered stages for a dream (`01_setup` to `06_pr`) and to the `ingest/`, `lint/`
  and `setup/` routes, each with its own contract. A run writes one folder per stage under
  `~/.cache/morpheus/`. Its rules are in `references/`, and its scripts:
  - `scripts/filter.py` copies a tier's allowed sessions and memory files, or for an ingest the
    notes named, into a work dir. It drops any session or file that matches the tier's deny
    patterns, before the model sees anything.
  - `scripts/check.py` checks a tier: `INDEX.md` under a line limit, every page linked, every
    link resolving (out of the tier too, given the repo's root, or never out of it when the tier
    is self-contained), valid frontmatter outside project areas. With `--title`, it checks a PR
    or commit title.
  - `scripts/branch.py` branches the tier clone for a dream or a remember, from a fresh
    `origin/<base>`, and stops if the clone has uncommitted changes.
  - `scripts/setup_tier.py` clones a tier repo and adds the tier's table to the user's config,
    with the sources it finds on this machine.
  - `scripts/open_pr.py` runs the tier's PR command. Before it pushes, it refuses a title or
    commit that doesn't start with the kind, and a change outside the tier's folder. Given the
    filter's `manifest.json`, it starts the PR body with the filter's counts.
- `skills/remember/`: proposes one topic to a tier as a small PR, from inside a session.
- `skills/dream/references/morpheus.toml.example`: each user's config, one table per tier: the clone and the tier's
  folder in it, sources, an optional prepare command, the PR command.
- `example/morpheus.toml`: a tier's own rules, kept in the tier's folder: deny patterns, model
  hint, INDEX line limit, whether the tier is self-contained. Everyone who dreams the tier gets
  them.

The scripts use only the Python standard library (3.11 or later) and run with `uv run`, or
`python3` where uv isn't installed.

## Install

1. Create a tier repo in your forge, or a folder in a repo you have, such as a notes vault (start
   from `example/`). Protect the repo's `main`, so only reviewed PRs reach it. Add a secret
   scanner (such as `gitleaks`) to its pre-commit or CI.
2. Check it out where agents can read it, and keep that checkout pulled.
3. Load the tier's `INDEX.md` in every session:
   - Claude Code: `ln -s /path/to/repo/<prefix>/INDEX.md ~/.claude/rules/org-memory.md`
   - OpenCode: add the path to `instructions` in `~/.config/opencode/opencode.json`, or link it
     as `~/.config/opencode/AGENTS.md` if you have no global AGENTS.md.
4. Install the skills. In Claude Code: `/plugin install morpheus --marketplace atlas-analytics-lab/Atlas`.
   For OpenCode, Codex and others: `npx skills add atlas-analytics-lab/Atlas -g`.
5. Put the tier's rules in its folder: copy `example/morpheus.toml` there and merge it by PR. The filter reads it from `origin/<base>`, so a dream branch can't change it.
6. For each user who runs dream, ask an agent to "set up morpheus for org". The dream skill's
   `setup/` route clones the repo, proposes sources and a PR command, and writes
   `~/.config/morpheus/morpheus.toml` (or `$MORPHEUS_CONFIG`). To write it by hand, start from
   `skills/dream/references/morpheus.toml.example`. Give `repo` its own clone (not the checkout agents read), with a
   remote the PR command can push to: a fork, or a review ref. Set `prefix` when the tier is a
   folder of the repo.

## Run dream by hand

In a Claude Code or OpenCode session, as the user that can read the tier's sources, on a model
the tier allows:

> dream for org

The skill filters the sessions into `~/.cache/morpheus/<tier>-<date>/`, reads only that, commits
its changes on a `dream/<tier>-<date>` branch in the tier clone, runs `check.py`, and opens the PR.

> ingest notes/reading-list.md into org

> lint org

An ingest reads the named notes of the tier's repo (from outside the tier's folder) through the
same filter, and cites each in the pages it changes. A lint reads only the tier.

To see what the model would get, run the filter alone:

```bash
uv run skills/dream/scripts/filter.py --tier org --out /tmp/dream-preview
```

Run one dream per tier. A tier whose readers are a smaller group should be dreamed by a user
and a model that group trusts, over that group's sessions only.

## Sources

| `kind` | What | Checked on |
|---|---|---|
| `claude-jsonl` | Claude Code sessions: one JSONL file per session under `~/.claude/projects/<project>/` | Claude Code, 2026-10 |
| `files` | Plain memory files, such as Claude Code auto memory in `~/.claude/projects/*/memory/` | |
| `opencode-sqlite` | OpenCode sessions in `~/.local/share/opencode/opencode.db`: tables `session`, `message` and `part` (1.x), and `session_v2` and `session_message` (2.0, which keeps the 1.x tables for older sessions) | OpenCode 1.18 and 2.0.30 |

Older OpenCode versions kept sessions as JSON files under `~/.local/share/opencode/storage/`;
that layout is not supported.

## Security

- **Review dream PRs like code.** A merged page is loaded into every agent's context on that
  tier. A wrong memory spreads; agents copy what memory tells them.
- **Transcripts carry text nobody on your team wrote:** web pages, issue comments, tool output.
  Someone can plant instructions there, hoping dream turns them into memory. The skill treats
  that text as data and flags proposals that rest on it, but the review is the only real gate.
  Check each change's evidence.
- **The filter is the only thing that keeps data out of a tier.** It drops whole sessions on a
  plain regex match. Deny patterns are blunt: test them with a dry run of the filter, and prefer
  a stricter pattern to a leak. They match the messages, not the instruction files a tool
  records.
- **Transcripts hold secrets** that passed through a session. The filter drops any session that
  holds a private key or a common API token's shape, on every tier. The skill tells the model not to
  copy any; a secret scanner on the tier repo catches what slips through. PR bodies are not
  scanned.
- The model that runs a tier's dream reads everything the filter keeps. Pick it per tier.
