# /// script
# requires-python = ">=3.11"
# ///
"""Check a tier against CONVENTIONS.md. Prints each problem; exits 1 if any.

    uv run check.py path/to/tier [--root path/to/repo] [--max-lines N]
    uv run check.py --title "dream: org, 2026-01-31"

The tier is a repo, or a folder of one (its prefix); give --root the repo's root, so links out of
the tier are checked too. A tier whose morpheus.toml sets `self_contained = true` may link nothing
outside its folder, and --root is ignored. The limit defaults to the tier's `index_max_lines`,
else 60. --title checks a PR or commit title alone.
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
LINK = re.compile(r"\]\(<?([^)<>\n]+?)>?\)")
TITLE_ATTR = re.compile(r'\s+"[^"]*"$')  # [text](target "title")
SCHEME = re.compile(r"[A-Za-z][\w+.-]*:")  # https:, mailto: and the like: not a file
WIKILINK = re.compile(r"\[\[([^\]|#]*)(?:#[^\]|]*)?(?:\|[^\]]*)?\]\]")
CODE = re.compile(r"```.*?```|`[^`\n]*`", re.S)
SKIP = {"INDEX.md", "README.md"}  # files at the tier's root that carry no frontmatter
AREA = "AGENTS.md"  # marks a folder of the tier as a project area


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
    the first file, the tier's first, whose path ends with the link's."""

    def __init__(self, tier, root):
        self.tier, self.root, self._files = tier, root, None

    def files(self):
        """(path parts from the root, resolved file) for each file, the tier's first."""
        if self._files is None:
            found = {}
            for base in (self.tier, self.root):
                for f in sorted(base.rglob("*")):
                    parts = f.relative_to(self.root).parts
                    if f.is_file() and not any(p.startswith(".") for p in parts):
                        found.setdefault(f.resolve(), parts)
            self._files = [(parts, f) for f, parts in found.items()]
        return self._files

    def find(self, target):
        target = target.strip()
        for base in (self.root, self.tier):
            for t in (target, target + ".md"):
                if (base / t).is_file():
                    return (base / t).resolve()
        want = Path(target).parts
        for parts, f in self.files():
            stem = parts[:-1] + (Path(parts[-1]).stem,) if f.suffix == ".md" else parts
            if want in (parts[-len(want):], stem[-len(want):]):
                return f
        return None


def links(text):
    """The markdown and wiki links in a page, outside code: (kind, target) pairs."""
    text = CODE.sub("", text)
    md = (unquote(TITLE_ATTR.sub("", t).split("#")[0]).strip() for t in LINK.findall(text))
    return [("md", t) for t in md if t and not SCHEME.match(t)] + \
           [("wiki", t) for t in WIKILINK.findall(text) if t.strip()]


def check(tier, max_lines=60, root=None, self_contained=False):
    tier = Path(tier).resolve()
    root = Path(root).resolve() if root and not self_contained else tier
    if not tier.is_relative_to(root):
        return [f"{tier} is not inside {root}"]
    index = tier / "INDEX.md"
    if not index.is_file():
        return ["INDEX.md is missing"]
    problems = []
    n = len(index.read_text().splitlines())
    if n > max_lines:
        problems.append(f"INDEX.md has {n} lines; the limit is {max_lines}")

    # Every link on every page must resolve: in the tier, or out of it when the repo's root is
    # given. A self-contained tier may not link out of its folder at all.
    resolver = Resolver(tier, root)
    pages = [f for f in sorted(tier.rglob("*.md")) if not f.relative_to(tier).parts[0].startswith(".")]
    edges = {}
    for f in pages:
        rel = f.relative_to(tier)
        edges[f.resolve()] = out = []
        for kind, target in links(f.read_text()):
            t = (f.parent / target).resolve() if kind == "md" else resolver.find(target)
            shown = f"[[{target}]]" if kind == "wiki" else target
            if t is not None and not t.is_relative_to(root):
                if self_contained:
                    problems.append(f"{rel}: link out of the tier {shown}")
                continue  # a link out of the repo, such as a project's own docs
            if t is None or not t.is_file():
                problems.append(f"{rel}: broken link {shown}")
            elif t.is_relative_to(tier) and t.suffix == ".md":
                out.append(t)

    # Every page must be reachable from INDEX.md through links: INDEX -> projects -> topics.
    seen, todo = set(), [index.resolve()]
    while todo:
        f = todo.pop()
        if f not in seen:
            seen.add(f)
            todo.extend(edges.get(f, []))

    # A folder with its own AGENTS.md is a project area: only that AGENTS.md must be reachable,
    # and none of its pages needs frontmatter.
    areas = [f.parent for f in pages if f.name == AREA and f.parent != tier]
    for f in pages:
        rel = f.relative_to(tier)
        if f.name in SKIP and f.parent == tier:
            continue
        in_area = any(f.is_relative_to(a) for a in areas)
        if in_area and not (f.name == AREA and f.parent in areas):
            continue
        if f.resolve() not in seen:
            problems.append(f"{rel}: not linked from INDEX.md or a page it links")
        if in_area:
            continue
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
    ap.add_argument("--root", help="the repo's root, when the tier is a folder of it; ignored for a self-contained tier")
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
    rules = tomllib.loads(policy.read_text()) if policy.is_file() else {}
    limit = a.max_lines or rules.get("index_max_lines", 60)
    problems = check(a.tier, limit, a.root, rules.get("self_contained", False))
    print("\n".join(problems) or "ok")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
