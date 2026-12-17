# /// script
# requires-python = ">=3.11"
# ///
"""Run a tier's pr_command from its repo clone, on the branch that is checked out.

    uv run open_pr.py --tier org --title "dream: org, 2026-01-31" --body ~/.cache/morpheus/org-2026-01-31/pr.md \
        --manifest ~/.cache/morpheus/org-2026-01-31/manifest.json

Before anything is pushed, it refuses a title or commit subject that doesn't start with the kind
(dream:, ingest:, lint:, remember:), and a branch that changes a file outside the tier's prefix.
pr_command gets DREAM_TIER, DREAM_BRANCH, DREAM_BASE, DREAM_TITLE and DREAM_BODY_FILE. With
--manifest, the body sent starts with the filter's counts, so nobody types them.
"""

import argparse
import json
import os
import subprocess
import sys
import tempfile

from check import commit_problems, scope_problems, title_problem
from filter import DEFAULT_CONFIG, load_tier


def counts(manifest):
    """The PR body's first line, from the filter's manifest.json."""
    with open(os.path.expanduser(manifest)) as f:
        m = json.load(f)
    if m.get("notes"):
        return f"Read {len(m['notes'])} notes; the filter dropped {m['dropped']}."
    return f"Read {len(m['kept'])} sessions and {len(m['memory'])} memory files; the filter dropped {m['dropped']}."


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--config", default=DEFAULT_CONFIG)
    ap.add_argument("--tier", required=True)
    ap.add_argument("--title", required=True)
    ap.add_argument("--body", required=True, help="a markdown file with the PR description")
    ap.add_argument("--manifest", help="the filter's manifest.json; its counts head the body")
    a = ap.parse_args()
    t = load_tier(a.config, a.tier)
    git = lambda *args: subprocess.run(["git", "-C", t["repo"], *args], capture_output=True, text=True, check=True).stdout.strip()
    branch = git("branch", "--show-current")
    if branch in ("", t["base"]):
        sys.exit(f"on {branch or 'a detached HEAD'}: commit the change on its own branch first")
    if git("status", "--porcelain"):
        sys.exit("the tier repo has uncommitted changes")
    ref = f"origin/{t['base']}"
    problems = [p for p in [title_problem(a.title)] if p] + commit_problems(t["repo"], ref) \
        + scope_problems(t["repo"], ref, t["prefix"])
    if problems:
        sys.exit("not pushed:\n" + "\n".join(problems))
    body = os.path.abspath(os.path.expanduser(a.body))
    with tempfile.NamedTemporaryFile("w", suffix=".md") as full:
        if a.manifest:
            with open(body) as f:
                full.write(f"{counts(a.manifest)}\n\n{f.read()}")
            full.flush()
            body = full.name
        env = os.environ | {"DREAM_TIER": a.tier, "DREAM_BRANCH": branch, "DREAM_BASE": t["base"],
                            "DREAM_TITLE": a.title, "DREAM_BODY_FILE": body}
        sys.exit(subprocess.run(t["pr_command"], shell=True, cwd=t["repo"], env=env).returncode)


if __name__ == "__main__":
    main()
