# Atlas

You are in Atlas: agent tools as plain folders. Each tool is a skill folder that is also an
ICM workspace (Interpretable Context Methodology): its `SKILL.md` is the entry, an optional
`CONTEXT.md` routes to numbered stages, and each stage's `CONTEXT.md` is its contract. The same
folder works installed as a skill or opened here, from the top.

## Where to go

| To | Read |
|---|---|
| propose what agents learned to an org-memory tier, ingest notes into it, or lint it | `atlas/morpheus/skills/dream/SKILL.md` |
| propose one fact to an org-memory tier | `atlas/morpheus/skills/remember/SKILL.md` |
| apply one of the 24 engineering principles | `atlas/principles/skills/principle-<name>/SKILL.md`; list the folder to see them |
| understand a tool before using it | its plugin's `README.md` |
| add or change a tool in this repo | `README.md`, section "Add a tool" |

When you run a tool from here, the skill folder you entered is `$SKILL`. Run its files from
there; a run never writes into this repo.

## Where output goes

Outside this repo, where the user configures it. Each tool's `CONTEXT.md` names the place and
the config that sets it.
