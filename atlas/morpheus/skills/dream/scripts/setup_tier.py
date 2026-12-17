# /// script
# requires-python = ">=3.11"
# ///
"""Clone a tier repo and add the tier's table, with the sources found here, to the morpheus config.

    uv run setup_tier.py --tier org --url https://git.example.com/org/memory-org.git --pr-command - --print <<'EOF'
    git push fork "HEAD:$DREAM_BRANCH" && gh pr create ...
    EOF

--prefix names the tier's folder when the tier is a folder of a larger repo.
--print shows the table and changes nothing. Without it, the script clones the repo to
~/.local/share/morpheus/<tier> (unless that clone already has this origin) and appends the
table. It never changes a tier's existing table, nor writes a file that starts with
`# Ansible managed`: it prints the table to add there instead.
"""

import argparse
import os
import re
import subprocess
import sys
import tomllib

from filter import DEFAULT_CONFIG

CLONES = "~/.local/share/morpheus"
# What each source kind reads by default, and the path whose presence means this machine has it.
SOURCES = {
    "claude-jsonl": ("~/.claude/projects", {"glob": "~/.claude/projects/*/*.jsonl"}),
    "files": ("~/.claude/projects", {"glob": "~/.claude/projects/*/memory/*.md"}),
    "opencode-sqlite": ("~/.local/share/opencode/opencode.db", {"path": "~/.local/share/opencode/opencode.db"}),
}
MANAGED = "# Ansible managed"


def detect():
    """The source kinds whose default location exists on this machine."""
    return [k for k, (where, _) in SOURCES.items() if os.path.exists(os.path.expanduser(where))]


def toml_str(s):
    # A literal string keeps a shell command's quotes and $ as written, as in morpheus.toml.example.
    if "'''" not in s and not s.startswith("\n") and not s.endswith("'"):
        return f"'''{s}'''"
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'


def table(tier, pr_command, kinds, prefix=""):
    lines = [f"[tiers.{tier}]", f'repo = "{CLONES}/{tier}"']
    if prefix:
        lines.append(f'prefix = "{prefix}"')
    lines.append(f"pr_command = {toml_str(pr_command)}")
    for k in kinds:
        lines += ["", f"[[tiers.{tier}.sources]]", f'kind = "{k}"']
        lines += [f'{key} = "{val}"' for key, val in SOURCES[k][1].items()]
    return "\n".join(lines) + "\n"


def clone(url, dest):
    """Clone url to dest, or reuse dest if it is already a clone of url."""
    if os.path.exists(dest):
        r = subprocess.run(["git", "-C", dest, "remote", "get-url", "origin"], capture_output=True, text=True)
        have = r.stdout.strip()
        if r.returncode or have.rstrip("/").removesuffix(".git") != url.rstrip("/").removesuffix(".git"):
            sys.exit(f"{dest} exists and is not a clone of {url} (origin: {have or 'none'}): move it, or ask the user")
        print(f"{dest} is already a clone of {url}", file=sys.stderr)
        return
    if subprocess.run(["git", "clone", "-q", url, dest]).returncode:
        sys.exit(f"git clone {url} failed; nothing written")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--config", default=DEFAULT_CONFIG)
    ap.add_argument("--tier", required=True)
    ap.add_argument("--url", required=True, help="the tier repo's clone URL")
    ap.add_argument("--prefix", default="", help="the tier's folder in the repo, when the tier is not the whole repo")
    ap.add_argument("--pr-command", required=True, help="the tier's pr_command, or - to read it from stdin")
    ap.add_argument("--sources", help=f"comma-separated kinds to use ({', '.join(SOURCES)}); default: those found here")
    ap.add_argument("--print", action="store_true", help="print the table and change nothing")
    a = ap.parse_args()

    if not re.fullmatch(r"[A-Za-z0-9_-]+", a.tier):
        sys.exit(f"tier name {a.tier!r}: use letters, digits, - and _ only")
    prefix = a.prefix.strip("/")
    if not re.fullmatch(r"[^\"\\\n]*", prefix) or ".." in prefix.split("/"):
        sys.exit(f"prefix {a.prefix!r}: give a folder in the repo, such as Memory")
    pr_command = (sys.stdin.read() if a.pr_command == "-" else a.pr_command).strip()
    if not pr_command:
        sys.exit("pr_command is empty")
    kinds = a.sources.split(",") if a.sources else detect()
    if unknown := [k for k in kinds if k not in SOURCES]:
        sys.exit(f"unknown source kind {', '.join(unknown)}; known: {', '.join(SOURCES)}")
    if not kinds:
        print("no sources found here: dream will have nothing to read", file=sys.stderr)

    path = os.path.expanduser(a.config)
    text = open(path).read() if os.path.exists(path) else ""
    try:
        tiers = tomllib.loads(text).get("tiers", {})
    except tomllib.TOMLDecodeError as e:
        sys.exit(f"{a.config} is not valid TOML ({e}); fix it first")
    if a.tier in tiers:
        sys.exit(f"{a.config} already has a table for tier {a.tier!r}; it is left as it is: change it by hand")
    new = table(a.tier, pr_command, kinds, prefix)
    # The table must read back as written, whatever the pr_command holds.
    parsed = tomllib.loads(text + "\n" + new)["tiers"][a.tier]
    if parsed["pr_command"] != pr_command or parsed.get("prefix", "") != prefix or [s["kind"] for s in parsed.get("sources", [])] != kinds:
        sys.exit("the table would not read back as given; write it by hand")

    managed = text.startswith(MANAGED)
    if a.print:
        print(new, end="")
        print(f"would clone {a.url} to {CLONES}/{a.tier} and append this to {a.config}"
              + (f"; that file is {MANAGED[2:]}, so add it there by hand" if managed else ""), file=sys.stderr)
        return
    clone(a.url, os.path.expanduser(f"{CLONES}/{a.tier}"))
    if managed:
        print(new, end="")
        sys.exit(f"{a.config} starts with {MANAGED!r}: not written. Add the table above where that file is managed")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "a") as f:
        f.write(("\n" if text and not text.endswith("\n") else "") + ("\n" if text else "") + new)
    print(f"added tier {a.tier} to {a.config}", file=sys.stderr)


if __name__ == "__main__":
    main()
