"""The plugin adds one test per rule to a project's run, set up from the project's pyproject.toml.

Each test builds a small project with pytester and runs pytest on it.
"""

import subprocess

import pytest

from atlas_checks.plugin import RULES

CLEAN = {
    "src/demo/__init__.py": '"""Demo."""\n',
    "src/demo/errors.py": '"""Errors."""\n\n\nclass DemoError(Exception):\n    """Base."""\n',
    "src/demo/cli.py": (
        '"""The command."""\nimport logging\nimport os\nimport sys\n\nlogger = logging.getLogger(__name__)\n\n\n'
        "def configure_logging():\n    logging.basicConfig()\n\n\n"
        'def main():\n    configure_logging()\n    return os.getenv("X")\n\n\n'
        'if __name__ == "__main__":\n    sys.exit(main())\n'
    ),
    "tests/test_demo.py": "def test_demo():\n    pass\n",
}

# One of each thing the rules look for, built from parts so this file doesn't hold them.
TODO, HOME = "TO" + "DO", "/" + "home"
BROKEN = {
    "src/demo/bad.py": (
        '"""Breaks every rule."""\nimport logging\nimport os\nimport sys\nfrom dataclasses import dataclass\n\n'
        f"API_KEY = os.getenv('KEY')  # {TODO} move\n"
        "\n\n@dataclass\nclass Point:\n    x: int\n\n\n"
        "class Oops(ValueError):\n    pass\n\n\n"
        "def _helper():\n    logging.basicConfig()\n    sys.exit(1)\n"
    ),
    "notes.md": f"keys are in {HOME}/alice\n",
}


def make_project(pytester: pytest.Pytester, settings: str, files: dict[str, str], *, git: bool = True) -> None:
    """A project named demo, with `settings` as its [tool.atlas-checks] table and `files` written into it."""
    pytester.makefile(
        ".toml",
        pyproject=f'[project]\nname = "demo"\n\n[tool.pytest.ini_options]\ntestpaths = ["tests"]\n\n'
        f"[tool.atlas-checks]\n{settings}\n",
    )
    for name, text in files.items():
        path = pytester.path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
    pytester.syspathinsert(pytester.path / "src")
    if git:
        subprocess.run(["git", "init", "-q"], cwd=pytester.path, check=True)
        subprocess.run(["git", "add", "."], cwd=pytester.path, check=True)


def test_a_clean_project_passes_every_rule(pytester):
    make_project(pytester, 'base-exception = "demo.errors.DemoError"', CLEAN)
    result = pytester.runpytest("-v")
    result.assert_outcomes(passed=1 + len(RULES))
    result.stdout.fnmatch_lines([f"atlas-checks::{rule} PASSED*" for rule in RULES], consecutive=False)


def test_each_rule_fails_on_what_breaks_it(pytester):
    make_project(pytester, 'base-exception = "demo.errors.DemoError"', CLEAN | BROKEN)
    result = pytester.runpytest()
    result.assert_outcomes(passed=1, failed=len(RULES))
    result.stdout.fnmatch_lines(
        [
            "*frozen-dataclasses*",
            "src/demo/bad.py: Point",
            "*no-private-module-functions*",
            "src/demo/bad.py: _helper",
            "*only-main-exits*",
            "src/demo/bad.py:7 getenv",
            "src/demo/bad.py:21 exit",
            "*only-main-configures-logging*",
            "src/demo/bad.py:20 basicConfig",
            "*exceptions-derive-from-base*",
            "demo.bad.Oops",
            "*todos-cite-an-issue*",
            "src/demo/bad.py:7",
            "*no-personal-details*",
            "notes.md:1 home path",
        ],
        consecutive=False,
    )


def test_a_disabled_rule_is_skipped_with_its_reason(pytester):
    settings = 'base-exception = "demo.errors.DemoError"\ndisable = [{rule = "no-personal-details", reason = "docs"}]'
    make_project(pytester, settings, CLEAN | {"notes.md": BROKEN["notes.md"]})
    result = pytester.runpytest("-rs")
    result.assert_outcomes(passed=len(RULES), skipped=1)
    result.stdout.fnmatch_lines(["SKIPPED*disabled in [[]tool.atlas-checks[]]: docs"])


def test_a_disable_entry_without_a_reason_stops_the_run(pytester):
    make_project(pytester, 'disable = [{rule = "frozen-dataclasses"}]', CLEAN)
    result = pytester.runpytest()
    assert result.ret == pytest.ExitCode.USAGE_ERROR
    result.stderr.fnmatch_lines(["*disable entries are*"])


def test_an_unknown_rule_or_setting_stops_the_run(pytester):
    make_project(pytester, 'disable = [{rule = "no-such-rule", reason = "x"}]', CLEAN)
    assert pytester.runpytest().ret == pytest.ExitCode.USAGE_ERROR
    make_project(pytester, 'pakage = "src/demo"', CLEAN)
    assert pytester.runpytest().ret == pytest.ExitCode.USAGE_ERROR


def test_rules_without_what_they_need_are_skipped_with_the_reason(pytester):
    # No base-exception setting, and no git repository.
    make_project(pytester, "", CLEAN, git=False)
    result = pytester.runpytest("-rs")
    result.assert_outcomes(passed=1 + len(RULES) - 3, skipped=3)
    result.stdout.fnmatch_lines(["*set base-exception*", "*not in a git repository*"], consecutive=False)


def test_a_missing_package_is_skipped_with_the_reason(pytester):
    make_project(pytester, 'package = "src/nothing"', CLEAN)
    result = pytester.runpytest("-rs")
    result.stdout.fnmatch_lines(["*no package at src/nothing*"])


def test_a_run_of_named_files_leaves_the_checks_out(pytester):
    make_project(pytester, "", CLEAN)
    pytester.runpytest("tests/test_demo.py").assert_outcomes(passed=1)


def test_k_selects_among_the_checks(pytester):
    make_project(pytester, "", CLEAN)
    pytester.runpytest("-k", "frozen").assert_outcomes(passed=1)
    pytester.runpytest("-k", "atlas_checks").assert_outcomes(passed=len(RULES) - 1, skipped=1)  # no base-exception
