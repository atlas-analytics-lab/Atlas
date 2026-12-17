import json
import subprocess
import sys
from pathlib import Path

from test_filter import config, prefix_clone, tier_clone

SCRIPT = Path(__file__).parents[1] / "skills/dream/scripts/open_pr.py"


def test_manifest_counts_head_the_body(tmp_path):
    clone = tier_clone(tmp_path, None)
    subprocess.run(["git", "-C", str(clone), "switch", "-qc", "dream/org-2026-01-31"], check=True)
    sent = tmp_path / "sent.md"
    cfg = config(tmp_path, f"[tiers.org]\nrepo = \"{clone}\"\n"
                           f"pr_command = '''cp \"$DREAM_BODY_FILE\" {sent} && echo \"$DREAM_BRANCH $DREAM_BASE\"'''\n")
    work = tmp_path / "work"
    work.mkdir()
    (work / "pr.md").write_text("## Changes\n")
    (work / "manifest.json").write_text(json.dumps(
        {"kept": [{"id": "a"}, {"id": "b"}], "memory": ["m.md"], "dropped": 4, "dropped_by_pattern": {"x": 4}}))
    run = lambda *extra: subprocess.run([sys.executable, str(SCRIPT), "--config", cfg, "--tier", "org", "--title", "dream: org, 2026-01-31",
                                         "--body", str(work / "pr.md"), *extra], capture_output=True, text=True)
    r = run("--manifest", str(work / "manifest.json"))
    assert r.returncode == 0, r.stderr
    assert r.stdout.strip() == "dream/org-2026-01-31 trunk"
    assert sent.read_text() == "Read 2 sessions and 1 memory files; the filter dropped 4.\n\n## Changes\n"
    assert (work / "pr.md").read_text() == "## Changes\n"  # the agent's file is left as written
    # Without a manifest, the body goes as it is.
    assert run().returncode == 0 and sent.read_text() == "## Changes\n"


def commit(clone, path, subject):
    p = clone / path
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(f"{subject}\n")
    subprocess.run(["git", "-C", str(clone), "add", "-A"], check=True)
    subprocess.run(["git", "-C", str(clone), "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", subject],
                   check=True)


def prefix_pr(tmp_path, title="remember: uv only"):
    """open_pr on the prefix tier; returns the run and whether pr_command ran (it pushes)."""
    clone = tmp_path / "clone"
    pushed = tmp_path / "pushed"
    cfg = config(tmp_path, f'[tiers.org]\nrepo = "{clone}"\nprefix = "Memory"\npr_command = "touch {pushed}"\n')
    (tmp_path / "pr.md").write_text("## Changes\n")
    r = subprocess.run([sys.executable, str(SCRIPT), "--config", cfg, "--tier", "org", "--title", title,
                        "--body", str(tmp_path / "pr.md")], capture_output=True, text=True)
    return r, pushed.exists()


def test_prefix_pr_inside_the_tier(tmp_path):
    clone = prefix_clone(tmp_path)
    subprocess.run(["git", "-C", str(clone), "switch", "-qc", "remember/uv-only"], check=True)
    commit(clone, "Memory/topics/uv.md", "remember: uv only")
    r, pushed = prefix_pr(tmp_path)
    assert r.returncode == 0 and pushed, r.stderr


def test_prefix_pr_touching_outside_is_refused(tmp_path):
    clone = prefix_clone(tmp_path)
    subprocess.run(["git", "-C", str(clone), "switch", "-qc", "remember/uv-only"], check=True)
    commit(clone, "Memory/topics/uv.md", "remember: uv only")
    commit(clone, "notes/todo.md", "remember: and a note")
    r, pushed = prefix_pr(tmp_path)
    assert r.returncode == 1 and not pushed
    assert "notes/todo.md: outside the tier's folder Memory/" in r.stderr
    # A move out of the tier names both sides.
    subprocess.run(["git", "-C", str(clone), "reset", "-q", "--hard", "HEAD~1"], check=True)
    subprocess.run(["git", "-C", str(clone), "mv", "Memory/topics/uv.md", "uv.md"], check=True)
    subprocess.run(["git", "-C", str(clone), "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm",
                    "remember: move"], check=True)
    r, pushed = prefix_pr(tmp_path)
    assert r.returncode == 1 and not pushed and "uv.md: outside" in r.stderr


def test_titles_are_checked_before_pushing(tmp_path):
    clone = prefix_clone(tmp_path)
    subprocess.run(["git", "-C", str(clone), "switch", "-qc", "remember/uv-only"], check=True)
    commit(clone, "Memory/topics/uv.md", "Add uv page")
    r, pushed = prefix_pr(tmp_path, title="Remember: uv only")
    assert r.returncode == 1 and not pushed
    assert "title 'Remember: uv only' must start with the kind" in r.stderr
    assert "commit " in r.stderr and "'Add uv page'" in r.stderr


def test_ingest_counts(tmp_path):
    sys.path.insert(0, str(SCRIPT.parent))
    from open_pr import counts
    m = tmp_path / "manifest.json"
    m.write_text(json.dumps({"kept": [], "memory": [], "notes": ["a.md", "b.md"], "dropped": 1}))
    assert counts(m) == "Read 2 notes; the filter dropped 1."
