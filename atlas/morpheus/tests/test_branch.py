import datetime
import subprocess
import sys
from pathlib import Path

from test_filter import config, tier_clone

SCRIPT = Path(__file__).parents[1] / "skills/dream/scripts/branch.py"


def branch(cfg, *args):
    return subprocess.run([sys.executable, str(SCRIPT), "--config", cfg, "--tier", "org", *args],
                          capture_output=True, text=True)


def current(clone):
    return subprocess.run(["git", "-C", str(clone), "branch", "--show-current"],
                          capture_output=True, text=True).stdout.strip()


def test_dream_branch(tmp_path):
    clone = tier_clone(tmp_path, None)
    cfg = config(tmp_path, f'[tiers.org]\nrepo = "{clone}"\n')
    r = branch(cfg, "--kind", "dream")
    want = f"dream/org-{datetime.date.today().isoformat()}"
    assert r.returncode == 0, r.stderr
    assert r.stdout.strip() == want and current(clone) == want
    # The same dream twice on one day refuses, and stays where it is.
    r = branch(cfg, "--kind", "dream")
    assert r.returncode == 1 and "already exists" in r.stderr and current(clone) == want


def test_remember_branch(tmp_path):
    clone = tier_clone(tmp_path, None)
    cfg = config(tmp_path, f'[tiers.org]\nrepo = "{clone}"\n')
    r = branch(cfg, "--kind", "remember")
    assert r.returncode == 1 and "needs --slug" in r.stderr
    r = branch(cfg, "--kind", "remember", "--slug", "bad..slug")
    assert r.returncode == 1 and "not a valid branch name" in r.stderr
    r = branch(cfg, "--kind", "remember", "--slug", "uv-only")
    assert r.returncode == 0, r.stderr
    assert r.stdout.strip() == "remember/uv-only" == current(clone)


def test_dirty_clone_refuses(tmp_path):
    clone = tier_clone(tmp_path, None)
    cfg = config(tmp_path, f'[tiers.org]\nrepo = "{clone}"\n')
    (clone / "INDEX.md").write_text("# Changed\n")
    r = branch(cfg, "--kind", "dream")
    assert r.returncode == 1 and "uncommitted changes" in r.stderr and current(clone) == "trunk"


def test_branches_from_fresh_origin(tmp_path):
    clone = tier_clone(tmp_path, None)
    origin = tmp_path / "origin"
    (origin / "new.md").write_text("new\n")
    subprocess.run(["git", "-C", str(origin), "add", "-A"], check=True)
    subprocess.run(["git", "-C", str(origin), "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "new"],
                   check=True)
    cfg = config(tmp_path, f'[tiers.org]\nrepo = "{clone}"\n')
    assert branch(cfg, "--kind", "remember", "--slug", "x").returncode == 0
    assert (clone / "new.md").exists()


def test_lint_and_ingest_branches(tmp_path):
    clone = tier_clone(tmp_path, None)
    cfg = config(tmp_path, f'[tiers.org]\nrepo = "{clone}"\n')
    r = branch(cfg, "--kind", "lint")
    assert r.returncode == 0 and r.stdout.strip() == f"lint/org-{datetime.date.today().isoformat()}", r.stderr
    subprocess.run(["git", "-C", str(clone), "switch", "-q", "trunk"], check=True)
    r = branch(cfg, "--kind", "ingest")
    assert r.returncode == 1 and "--kind ingest needs --slug" in r.stderr
    r = branch(cfg, "--kind", "ingest", "--slug", "reading-notes")
    assert r.returncode == 0 and r.stdout.strip() == "ingest/reading-notes" == current(clone), r.stderr
