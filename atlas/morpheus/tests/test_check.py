import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "skills/dream/scripts"))
from check import check  # noqa: E402

EXAMPLE = Path(__file__).parents[1] / "example"


def test_example_passes():
    assert check(EXAMPLE) == []


def test_problems(tmp_path):
    repo = tmp_path / "tier"
    shutil.copytree(EXAMPLE, repo)
    (repo / "topics/orphan.md").write_text("---\nname: Orphan\ndescription: d\ntype: user\n---\nx\n")
    (repo / "topics/bad.md").write_text("no frontmatter\n")
    (repo / "INDEX.md").write_text((repo / "INDEX.md").read_text() + "- [Bad](topics/bad.md)\n- [Gone](topics/gone.md)\n")
    p = check(repo, max_lines=5)
    assert any(x.startswith("INDEX.md has") for x in p)
    assert "topics/orphan.md: not linked from INDEX.md or a page it links" in p
    assert "topics/bad.md: no frontmatter" in p
    assert "INDEX.md: broken link topics/gone.md" in p
    (repo / "topics/orphan.md").write_text("---\nname: Orphan\ntype: guess\n---\n")
    p = check(repo)
    assert "topics/orphan.md: frontmatter has no description" in p
    assert any("type 'guess'" in x for x in p)


def test_max_lines_from_policy(tmp_path):
    repo = tmp_path / "tier"
    shutil.copytree(EXAMPLE, repo)
    (repo / "morpheus.toml").write_text("index_max_lines = 3\n")
    r = subprocess.run([sys.executable, str(Path(__file__).parents[1] / "skills/dream/scripts/check.py"), str(repo)],
                       capture_output=True, text=True)
    assert r.returncode == 1 and "the limit is 3" in r.stdout


CHECK = Path(__file__).parents[1] / "skills/dream/scripts/check.py"


def cli(*args):
    return subprocess.run([sys.executable, str(CHECK), *args], capture_output=True, text=True)


def vault(tmp_path):
    """A repo whose tier is its Memory/ folder, beside notes the pages cite."""
    root = tmp_path / "vault"
    shutil.copytree(EXAMPLE, root / "Memory")
    (root / "notes").mkdir()
    (root / "notes/Release checklist.md").write_text("tag, build, publish\n")
    (root / "Memory/topics/release-process.md").write_text(
        (root / "Memory/topics/release-process.md").read_text()
        + "\nSources: [[notes/Release checklist]], [the checklist](../../notes/Release%20checklist.md).\n")
    # A wikilink by name reaches a page in the tier, and counts for reachability.
    (root / "Memory/topics/linters.md").write_text("---\nname: Linters\ndescription: d\ntype: reference\n---\nx\n")
    (root / "Memory/topics/python-tooling.md").write_text(
        (root / "Memory/topics/python-tooling.md").read_text() + "\nSee [[linters|the linters]].\n")
    return root


def test_prefix_tier_passes(tmp_path):
    root = vault(tmp_path)
    assert check(root / "Memory", root=root) == []
    r = cli(str(root / "Memory"), "--root", str(root))
    assert (r.returncode, r.stdout) == (0, "ok\n")


def test_links(tmp_path):
    root = vault(tmp_path)
    page = root / "Memory/topics/commit-style.md"
    page.write_text(page.read_text() + "\n[[no-such-page]] [[notes/gone]] [gone](../../notes/gone.md)\n"
                    "[[#Why]] `[[in code]]`\n```\n[x](nowhere.md)\n```\n[site](https://example.com/a.md)\n")
    p = check(root / "Memory", root=root)
    assert sorted(p) == ["topics/commit-style.md: broken link ../../notes/gone.md",
                         "topics/commit-style.md: broken link [[no-such-page]]",
                         "topics/commit-style.md: broken link [[notes/gone]]"]
    # Without the repo's root, the tier is the whole world: a link out of it can't be checked, and
    # a wikilink to a note outside it doesn't resolve.
    p = check(root / "Memory")
    assert "topics/commit-style.md: broken link ../../notes/gone.md" not in p
    assert "topics/release-process.md: broken link [[notes/Release checklist]]" in p
    r = cli(str(root / "Memory"), "--root", str(root))
    assert r.returncode == 1 and "broken link [[no-such-page]]" in r.stdout


def test_wikilink_orphan(tmp_path):
    root = vault(tmp_path)
    page = root / "Memory/topics/python-tooling.md"
    page.write_text(page.read_text().replace("[[linters|the linters]]", "linters"))
    assert check(root / "Memory", root=root) == ["topics/linters.md: not linked from INDEX.md or a page it links"]


def test_titles():
    for title, code in [("dream: org, 2026-01-31", 0), ("ingest: reading notes", 0), ("lint: org, 2026-01-31", 0),
                        ("remember: uv only", 0), ("Dream: org", 1), ("dream:org", 1), ("fix: typo", 1), ("", 1)]:
        r = cli("--title", title)
        assert r.returncode == code, (title, r.stdout)
    assert "must start with the kind" in cli("--title", "fix: typo").stdout
