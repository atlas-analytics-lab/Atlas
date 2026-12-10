import json
import subprocess
import sys
from pathlib import Path

from test_filter import config, tier_clone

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
    run = lambda *extra: subprocess.run([sys.executable, str(SCRIPT), "--config", cfg, "--tier", "org", "--title", "T",
                                         "--body", str(work / "pr.md"), *extra], capture_output=True, text=True)
    r = run("--manifest", str(work / "manifest.json"))
    assert r.returncode == 0, r.stderr
    assert r.stdout.strip() == "dream/org-2026-01-31 trunk"
    assert sent.read_text() == "Read 2 sessions and 1 memory files; the filter dropped 4.\n\n## Changes\n"
    assert (work / "pr.md").read_text() == "## Changes\n"  # the agent's file is left as written
    # Without a manifest, the body goes as it is.
    assert run().returncode == 0 and sent.read_text() == "## Changes\n"
