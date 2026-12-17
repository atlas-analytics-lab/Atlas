# /// script
# requires-python = ">=3.11"
# ///
"""Branch a tier clone for a change, from a clean, current origin/<base>.

    uv run branch.py --tier org --kind dream                     # dream/org-2026-01-31
    uv run branch.py --tier org --kind lint                      # lint/org-2026-01-31
    uv run branch.py --tier org --kind ingest --slug reading-list  # ingest/reading-list
    uv run branch.py --tier org --kind remember --slug uv-only   # remember/uv-only

Prints the branch name. Stops, changing nothing, if the clone has uncommitted changes or the
branch already exists.
"""

import argparse
import datetime
import subprocess
import sys

from check import KINDS
from filter import DEFAULT_CONFIG, load_tier

DATED = ("dream", "lint")  # kinds that cover the whole tier, named by date; the others need a slug


def branch_name(tier, kind, slug=None, date=None):
    if kind in DATED:
        return f"{kind}/{tier}-{(date or datetime.date.today()).isoformat()}"
    if not slug:
        sys.exit(f"--kind {kind} needs --slug")
    return f"{kind}/{slug}"


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--config", default=DEFAULT_CONFIG)
    ap.add_argument("--tier", required=True)
    ap.add_argument("--kind", required=True, choices=KINDS)
    ap.add_argument("--slug", help="a short name for the change; required for ingest and remember")
    a = ap.parse_args()
    t = load_tier(a.config, a.tier)
    branch = branch_name(a.tier, a.kind, a.slug)
    git = lambda *args: subprocess.run(["git", "-C", t["repo"], *args], capture_output=True, text=True)
    if git("check-ref-format", "--branch", branch).returncode:
        sys.exit(f"{branch!r} is not a valid branch name: pick another slug")
    if git("status", "--porcelain").stdout.strip():
        sys.exit(f"{t['repo']} has uncommitted changes: clean it up or ask the user, then rerun")
    r = git("fetch", "origin")
    if r.returncode:
        sys.exit(f"git fetch origin failed in {t['repo']}:\n{r.stderr.strip()}")
    if not git("rev-parse", "--verify", "--quiet", f"refs/heads/{branch}").returncode:
        sys.exit(f"branch {branch} already exists in {t['repo']}: finish or delete it first")
    r = git("switch", "-c", branch, f"origin/{t['base']}")
    if r.returncode:
        sys.exit(f"git switch failed in {t['repo']}:\n{r.stderr.strip()}")
    print(branch)


if __name__ == "__main__":
    main()
