# Atlas

Atlas is one repo for the agent tooling I write myself: skills, hooks, and larger kits that
used to live in separate repos. Each tool is a Claude Code plugin under `atlas/`,
and standard tools install it: Claude Code's `/plugin` and `npx skills`.


## Why one repo

As I began to build tooling, I wanted to centralize some of the learnings and patterns into a single place instead of having many different locations. This repo follows the idea that current agents can use plain files and folders and do not need a complicated setup.

## Layout

All tooling lives under `atlas/`, in folders that nest freely. Every tool is a Claude Code
plugin: a folder with `.claude-plugin/plugin.json`, holding skills, hooks and MCP servers. The
repo root is the plugin catalog, `.claude-plugin/marketplace.json`, which lists each plugin by
its path.

Each skill is also an [ICM](https://github.com/RinDig/icm-architect) workspace (Interpretable
Context Methodology): numbered folders carry the order of the work, and plain markdown files
carry each step's contract. A skill works two ways:

- **Installed as a skill.** `npx skills` or `/plugin` copies the skill folder, and the harness
  loads its `SKILL.md`.
- **Opened from the top.** An agent started in this repo reads `AGENTS.md`, which routes it to
  the same `SKILL.md`.

Both start from the same file, so there is one copy of each step. An install copies only the
skill's own folder, so a skill never links to a file outside it. A sibling skill installed with
it is the one exception.

```
AGENTS.md                   entry for an agent at the top: routes each task to a skill
CLAUDE.md                   @AGENTS.md
.claude-plugin/
  marketplace.json          the catalog: one entry per plugin under atlas/
atlas/
  morpheus/                 a plugin
    .claude-plugin/
      plugin.json           makes this folder a plugin
    skills/
      dream/                a skill, and an ICM workspace
        SKILL.md            the entry: frontmatter, what it does, "read CONTEXT.md"
        CONTEXT.md          the route: where things live, the stages, which stage runs next
        01_setup/
          CONTEXT.md        one stage's contract: inputs, do not load, process, outputs, check
        02_filter/ ...
        references/         rules every run reads
        scripts/            code the stages run
    hooks/hooks.json        hooks, if any
    .mcp.json               MCP servers, if any
check.sh                    checks the catalog, then that every skill stays self-contained
```

A skill with one job keeps its contract in `SKILL.md` and has no stages. Three real stages beat
seven imagined ones.

A run's files never go in this repo. Each skill's `CONTEXT.md` names where they go and the
config that sets it. Each stage writes its own folder there, ending in a `check.md` whose first
line is `pass` or `fail: <why>`. The next run reads those files to see which stage comes next.

## Install

```bash
npx skills add atlas-analytics-lab/Atlas -g                  # pick skills and harnesses
npx skills update -g                                  # pull new versions later
```

## Add a tool

1. Create a branch.
2. Add the folder with its `.claude-plugin/plugin.json`, and an entry in
   `.claude-plugin/marketplace.json`.
3. Add a route to `AGENTS.md`: a line per skill, or for a plugin of many small skills, one line
   naming where they are listed.
4. Run `./check.sh`. It fails when the catalog and the plugins disagree, or a skill links
   outside its folder, then runs `claude plugin validate .`
5. Open a pull request.
