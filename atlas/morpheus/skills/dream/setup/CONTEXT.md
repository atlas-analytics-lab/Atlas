# setup - set up a tier for this user

One job: add this user's config table for one tier, so `filter.py --show` finds it.
Run it when `01_setup` finds no config or no such tier, then go back to `01_setup`.

## Inputs

- Working (this run): the tier's name, its repo URL, and whether the tier is the whole repo or one
  folder of it (its prefix, such as `Memory`), from the user.
- Reference (every run): `$SKILL/references/morpheus.toml.example`

Do NOT load: any session, memory file or note. Setup only names sources; it never reads them.

## Process

1. Ask for the tier's name, repo URL and prefix. If a file in `~/.claude/rules/` links to a
   tier's `INDEX.md`, offer that checkout's `git remote get-url origin` as the URL and the folder
   `INDEX.md` sits in as the prefix, but don't clone into that checkout: agents read it, and dream
   needs its own clone.
2. Ask how PRs reach the forge, and write `pr_command` from the matching example in
   `morpheus.toml.example`.
3. Show the user the table `setup_tier.py` would add. It lists the sources found on this machine
   (Claude Code's sessions and auto memory, OpenCode's database), and changes nothing:
   ```bash
   uv run "$SKILL/scripts/setup_tier.py" --tier <tier> --url <url> [--prefix <folder>] --pr-command - --print <<'EOF'
   <pr_command>
   EOF
   ```
   The user confirms the sources. To keep only some, add `--sources <kind>,<kind>`.
4. Run the same command without `--print`. It clones the repo to
   `~/.local/share/morpheus/<tier>` (or reuses that clone if its origin is the URL) and appends
   the table to the config (`$MORPHEUS_CONFIG`, else
   `${XDG_CONFIG_HOME:-~/.config}/morpheus/morpheus.toml`). It never changes a tier's existing
   table. If the config starts with `# Ansible managed`, it writes nothing and prints the table:
   tell the user to add it where that file is managed.

The tier's deny patterns and model hint live in the tier's own `morpheus.toml` (in `$DIR`), not
here. If the tier has none, say so: the user adds it by PR.

## Outputs

- One new table in the user config, and the clone.

## Check

A person: show the user what dream would read, and they confirm it:
`uv run "$SKILL/scripts/filter.py" --tier <tier> --out "${XDG_CACHE_HOME:-$HOME/.cache}/morpheus/<tier>-preview"`.
