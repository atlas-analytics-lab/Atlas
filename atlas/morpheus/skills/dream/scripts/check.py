# /// script
# requires-python = ">=3.11"
# ///
"""Check a tier against CONVENTIONS.md. Prints each problem; exits 1 if any.

    uv run check.py path/to/tier [--root path/to/repo] [--max-lines N]
    uv run check.py --title "dream: org, 2026-01-31"

The tier is a repo, or a folder of one (its prefix); give --root the repo's root, so links out of
the tier are checked too. The limit defaults to the tier's morpheus.toml `index_max_lines`, else 60.
--title checks a PR or commit title alone.
"""

import argparse
import re
import subprocess
import sys
import tomllib
from pathlib import Path
from urllib.parse import unquote

TYPES = {"user", "feedback", "project", "reference"}
# What each change to a tier is: dream (from sessions), ingest (from notes), lint (a health
# check of the tier), remember (one fact from a session). PR and commit titles start with it.
KINDS = ("dream", "ingest", "lint", "remember")
TITLE = re.compile(rf"({'|'.join(KINDS)}): \S")
LINK = re.compile(r"\]\(<?([^)<>#]+?\.md)>?(?:#[^)]*)?\)")
WIKILINK = re.compile(r"\[\[([^\]|#]*)(?:#[^\]|]*)?(?:\|[^\]]*)?\]\]")
CODE = re.compile(r"```.*?```|`[^`\n]*`", re.S)
SKIP = {"INDEX.md", "README.md"}  # files at the tier's root that carry no frontmatter


def title_problem(title):
    """Why a PR or commit title is wrong, or None."""
    if not TITLE.match(title):
        return f"title {title!r} must start with the kind: {', '.join(k + ':' for k in KINDS)}"
    return None


def scope_problems(repo, ref, prefix):
    """The files the commits since ref change outside the tier's prefix, as problems."""
    prefix = prefix.strip("/")
    if not prefix:
        return []
    out = subprocess.run(["git", "-C", str(repo), "diff", "--name-only", "--no-renames", f"{ref}...HEAD"],
                         capture_output=True, text=True, check=True).stdout
    return [f"{p}: outside the tier's folder {prefix}/" for p in out.splitlines() if not p.startswith(prefix + "/")]


def commit_problems(repo, ref):
    """The commits since ref whose subject doesn't start with a kind."""
    out = subprocess.run(["git", "-C", str(repo), "log", "--format=%h %s", f"{ref}..HEAD"],
                         capture_output=True, text=True, check=True).stdout
    return [f"commit {sha}: {p}" for sha, _, subject in (l.partition(" ") for l in out.splitlines())
            if (p := title_problem(subject))]


def frontmatter(text):
    """Return the frontmatter's key: value pairs, or None if there is none."""
    lines = [l.strip() for l in text.split("\n")]
    if lines[0] != "---" or "---" not in lines[1:]:
        return None
    body = lines[1 : lines.index("---", 1)]
    return {k.strip(): v.strip() for k, v in (l.split(":", 1) for l in body if ":" in l)}


class Resolver:
    """Finds a wikilink's file as Obsidian does: a path from the repo's root (or the tier's), else
    a file of that name anywhere in the repo, the tier first."""

    def __init__(self, tier, root):
        self.tier, self.root, self._names = tier, root, None

    def names(self):
        if self._names is None:
            self._names = {}
            for base in (self.tier, self.root):
                for f in sorted(base.rglob("*")):
                    if f.is_file() and not any(p.startswith(".") for p in f.relative_to(self.root).parts):
                        self._names.setdefault(f.name, f.resolve())
                        if f.suffix == ".md":
                            self._names.setdefault(f.stem, f.resolve())
        return self._names

    def find(self, target):
        target = target.strip()
        for base in (self.root, self.tier):
            for t in (target, target + ".md"):
                if (base / t).is_file():
                    return (base / t).resolve()
        return self.names().get(Path(target).name)


def links(text):
    """The markdown and wiki links in a page, outside code: (kind, target) pairs."""
    text = CODE.sub("", text)
    return [("md", unquote(t)) for t in LINK.findall(text) if "://" not in t] + \
           [("wiki", t) for t in WIKILINK.findall(text) if t.strip()]


def check(tier, max_lines=60, root=None):
    tier = Path(tier).resolve()
    root = Path(root).resolve() if root else tier
    if not tier.is_relative_to(root):
        return [f"{tier} is not inside {root}"]
    index = tier / "INDEX.md"
    if not index.is_file():
        return ["INDEX.md is missing"]
    problems = []
    n = len(index.read_text().splitlines())
    if n > max_lines:
        problems.append(f"INDEX.md has {n} lines; the limit is {max_lines}")

    # Every page must be reachable from INDEX.md through links: INDEX -> projects -> topics.
    # Every link must resolve: in the tier, or out of it when the repo's root is given.
    resolver = Resolver(tier, root)
    seen, todo = set(), [index]
    while todo:
        f = todo.pop()
        if f in seen:
            continue
        seen.add(f)
        for kind, target in links(f.read_text()):
            t = (f.parent / target).resolve() if kind == "md" else resolver.find(target)
            if t is not None and not t.is_relative_to(root):
                continue  # a link out of the repo, such as a project's own docs
            if t is None or not t.is_file():
                shown = f"[[{target}]]" if kind == "wiki" else target
                problems.append(f"{f.relative_to(tier)}: broken link {shown}")
            elif t.is_relative_to(tier) and t.suffix == ".md":
                todo.append(t)

    for f in sorted(tier.rglob("*.md")):
        rel = f.relative_to(tier)
        if rel.parts[0].startswith(".") or f.name in SKIP and f.parent == tier:
            continue
        if f.resolve() not in seen:
            problems.append(f"{rel}: not linked from INDEX.md or a page it links")
        fm = frontmatter(f.read_text())
        if fm is None:
            problems.append(f"{rel}: no frontmatter")
            continue
        for key in ("name", "description", "type"):
            if not fm.get(key):
                problems.append(f"{rel}: frontmatter has no {key}")
        if fm.get("type") and fm["type"] not in TYPES:
            problems.append(f"{rel}: type {fm['type']!r} is not one of {', '.join(sorted(TYPES))}")
    return problems


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("tier", nargs="?", help="the tier's folder: the repo, or its prefix folder in the repo")
    ap.add_argument("--root", help="the repo's root, when the tier is a folder of it")
    ap.add_argument("--max-lines", type=int)
    ap.add_argument("--title", help="check this PR or commit title instead")
    a = ap.parse_args()
    if a.title is not None:
        problem = title_problem(a.title)
        print(problem or "ok")
        sys.exit(1 if problem else 0)
    if not a.tier:
        ap.error("give the tier's folder, or --title")
    policy = Path(a.tier) / "morpheus.toml"
    limit = a.max_lines or (tomllib.loads(policy.read_text()) if policy.is_file() else {}).get("index_max_lines", 60)
    problems = check(a.tier, limit, a.root)
    print("\n".join(problems) or "ok")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
