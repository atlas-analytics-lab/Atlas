#!/usr/bin/env bash
# The catalog must list exactly the plugins under atlas/: Claude Code and `npx skills` find tools only through it.
set -euo pipefail
cd "$(dirname "$0")"
listed=$(jq -r '.plugins[].source | ltrimstr("./")' .claude-plugin/marketplace.json | sort)
found=$(git ls-files -- 'atlas/**/.claude-plugin/plugin.json' | sed 's|/.claude-plugin/plugin.json$||' | sort)
if [ "$listed" != "$found" ]; then
  echo "catalog out of date (< listed without a plugin.json, > plugin not listed):" >&2
  diff <(echo "$listed") <(echo "$found") | grep '^[<>]' >&2
  exit 1
fi

# An install copies only the skill folder: every `$SKILL/...` path must exist inside it,
# and no file may climb out of it with ../../. AGENTS.md must route to every plugin.
fail=0
for skill in $(git ls-files -- 'atlas/**/SKILL.md' | xargs -n1 dirname); do
  files=$(git ls-files -co --exclude-standard -- "$skill" | grep '\.md$' || true)
  for f in $files; do
    if grep -n '\.\./\.\./' "$f" >&2; then echo "$f: links outside $skill" >&2; fail=1; fi
    for p in $(grep -o '\$SKILL/[A-Za-z0-9_./-]*' "$f" | sed 's|^\$SKILL/||; s|[.]$||' | sort -u); do
      [ -e "$skill/$p" ] || { echo "$f: \$SKILL/$p not found in $skill" >&2; fail=1; }
    done
  done
done
for plugin in $listed; do
  grep -q "$plugin/" AGENTS.md || { echo "AGENTS.md has no route to $plugin" >&2; fail=1; }
done
[ "$fail" = 0 ] || exit 1

claude plugin validate . >/dev/null && echo ok
