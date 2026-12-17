import json
import os
import subprocess
import sys
import tomllib
from pathlib import Path

from test_filter import prefix_clone, tier_clone

SCRIPTS = Path(__file__).parents[1] / "skills/dream/scripts"
# Quotes and $ that must reach the config as written.
PR = '''git push fork "HEAD:$DREAM_BRANCH" && jq -n --arg t "$DREAM_TITLE" '{title:$t}' > /dev/null'''


def setup(tmp_path, home, cfg, *args, stdin=PR):
    env = os.environ | {"HOME": str(home)}
    return subprocess.run([sys.executable, str(SCRIPTS / "setup_tier.py"), "--config", str(cfg),
                           "--tier", "org", "--url", str(tmp_path / "origin"), "--pr-command", "-", *args],
                          input=stdin, capture_output=True, text=True, env=env)


def home_with(tmp_path, claude=True, opencode=False):
    home = tmp_path / "home"
    home.mkdir()
    if claude:
        (home / ".claude/projects").mkdir(parents=True)
    if opencode:
        (home / ".local/share/opencode").mkdir(parents=True)
        (home / ".local/share/opencode/opencode.db").write_text("")
    return home


def test_print_changes_nothing(tmp_path):
    tier_clone(tmp_path, None)
    home = home_with(tmp_path, claude=True, opencode=False)
    cfg = tmp_path / "cfg/morpheus.toml"
    r = setup(tmp_path, home, cfg, "--print")
    assert r.returncode == 0, r.stderr
    t = tomllib.loads(r.stdout)["tiers"]["org"]
    assert t["repo"] == "~/.local/share/morpheus/org" and t["pr_command"] == PR
    assert [s["kind"] for s in t["sources"]] == ["claude-jsonl", "files"]
    assert not cfg.exists() and not (home / ".local/share/morpheus").exists()


def test_writes_and_refuses_to_change(tmp_path):
    tier_clone(tmp_path, None)
    home = home_with(tmp_path, claude=True, opencode=True)
    cfg = tmp_path / "morpheus.toml"
    cfg.write_text('[tiers.other]\nrepo = "/x"')  # no trailing newline
    r = setup(tmp_path, home, cfg)
    assert r.returncode == 0, r.stderr
    assert (home / ".local/share/morpheus/org/INDEX.md").exists()
    tiers = tomllib.loads(cfg.read_text())["tiers"]
    assert tiers["other"] == {"repo": "/x"}
    assert [s["kind"] for s in tiers["org"]["sources"]] == ["claude-jsonl", "files", "opencode-sqlite"]
    # The filter reads the new tier.
    r = subprocess.run([sys.executable, str(SCRIPTS / "filter.py"), "--config", str(cfg), "--tier", "org", "--show"],
                       capture_output=True, text=True, env=os.environ | {"HOME": str(home)})
    assert r.returncode == 0, r.stderr
    assert json.loads(r.stdout)["repo"] == str(home / ".local/share/morpheus/org")
    # A second run leaves the table alone.
    before = cfg.read_text()
    r = setup(tmp_path, home, cfg, "--sources", "files")
    assert r.returncode == 1 and "already has a table" in r.stderr and cfg.read_text() == before


def test_ansible_managed(tmp_path):
    tier_clone(tmp_path, None)
    home = home_with(tmp_path)
    cfg = tmp_path / "morpheus.toml"
    cfg.write_text("# Ansible managed\n")
    r = setup(tmp_path, home, cfg, "--sources", "files")
    assert r.returncode == 1 and "Ansible managed" in r.stderr
    assert cfg.read_text() == "# Ansible managed\n"
    assert [s["kind"] for s in tomllib.loads(r.stdout)["tiers"]["org"]["sources"]] == ["files"]
    # The clone is still made, and a rerun reuses it.
    assert (home / ".local/share/morpheus/org/.git").is_dir()
    assert "already a clone" in setup(tmp_path, home, cfg).stderr


def test_clone_with_another_origin(tmp_path):
    tier_clone(tmp_path, None)
    home = home_with(tmp_path)
    (home / ".local/share/morpheus/org").mkdir(parents=True)
    r = setup(tmp_path, home, tmp_path / "morpheus.toml")
    assert r.returncode == 1 and "is not a clone of" in r.stderr
    assert not (tmp_path / "morpheus.toml").exists()


def test_bad_input(tmp_path):
    home = home_with(tmp_path)
    cfg = tmp_path / "morpheus.toml"
    assert "unknown source kind" in setup(tmp_path, home, cfg, "--sources", "nope", "--print").stderr
    assert "empty" in setup(tmp_path, home, cfg, "--print", stdin="").stderr


def test_toml_str_round_trips():
    sys.path.insert(0, str(SCRIPTS))
    from setup_tier import toml_str
    for s in [PR, "echo '''x'''", "say 'hi'", 'a "b" \\ c']:
        assert tomllib.loads(f"k = {toml_str(s)}")["k"] == s


def test_prefix(tmp_path):
    prefix_clone(tmp_path)
    home = home_with(tmp_path)
    cfg = tmp_path / "morpheus.toml"
    assert "give a folder" in setup(tmp_path, home, cfg, "--prefix", "../up", "--print").stderr
    r = setup(tmp_path, home, cfg, "--prefix", "Memory/")
    assert r.returncode == 0, r.stderr
    assert tomllib.loads(cfg.read_text())["tiers"]["org"]["prefix"] == "Memory"
    r = subprocess.run([sys.executable, str(SCRIPTS / "filter.py"), "--config", str(cfg), "--tier", "org", "--show"],
                       capture_output=True, text=True, env=os.environ | {"HOME": str(home)})
    assert r.returncode == 0, r.stderr
    assert json.loads(r.stdout)["dir"] == str(home / ".local/share/morpheus/org/Memory")
