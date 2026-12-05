"""The pytest plugin: adds one test per rule to a project's test run, set up from its `pyproject.toml`.

pytest loads this module through the `pytest11` entry point in this package's `pyproject.toml`, so a project
gets the checks by installing the package; it writes no test file. The tests are named `atlas-checks::<rule>`.

They join a run of the whole suite (`pytest`, or `pytest -k ...`), not a run of named files or tests
(`pytest tests/test_x.py`), so running one test file doesn't also run every check.

The settings live in `[tool.atlas-checks]`; README.md lists them. A rule that needs a setting the project hasn't
given, or something the project doesn't have (a git repository), is skipped with the reason.

This module imports the project's modules (`importlib`) and lists its tracked files (`git`), so the ruff config
exempts it from the bans on both.
"""

import importlib
import pkgutil
import subprocess
import tomllib
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import pytest

from atlas_checks import rules

SETTINGS = {"package", "base-exception", "main", "logging-setup", "disable"}
# Tracked files the personal-details check doesn't read: a lock file holds package URLs, not anyone's details.
UNSCANNED = {"uv.lock"}


@dataclass(frozen=True, kw_only=True)
class Settings:
    """A project's `[tool.atlas-checks]` table, with defaults filled in."""

    root: Path
    package: Path
    base_exception: str | None
    main: str
    logging_setup: str
    disabled: dict[str, str]  # {rule: why the project turns it off}


def read_settings(root: Path) -> Settings:
    """The settings in `root/pyproject.toml`. Raises pytest.UsageError for a setting it doesn't know."""
    pyproject_path = root / "pyproject.toml"
    pyproject = tomllib.loads(pyproject_path.read_text()) if pyproject_path.is_file() else {}
    table = pyproject.get("tool", {}).get("atlas-checks", {})
    unknown = set(table) - SETTINGS
    if unknown:
        raise pytest.UsageError(f"[tool.atlas-checks] has unknown settings: {sorted(unknown)}")
    project_name = pyproject.get("project", {}).get("name", "")
    disabled = {}
    for entry in table.get("disable", []):
        if not (isinstance(entry, dict) and entry.get("rule") and entry.get("reason")):
            raise pytest.UsageError(
                f'[tool.atlas-checks] disable entries are {{rule = "...", reason = "..."}}: {entry}'
            )
        if entry["rule"] not in RULES:
            raise pytest.UsageError(f"[tool.atlas-checks] disables an unknown rule {entry['rule']!r}: {sorted(RULES)}")
        disabled[entry["rule"]] = entry["reason"]
    return Settings(
        root=root,
        package=root / table.get("package", "src/" + project_name.replace("-", "_")),
        base_exception=table.get("base-exception"),
        main=table.get("main", "main"),
        logging_setup=table.get("logging-setup", "configure_logging"),
        disabled=disabled,
    )


def package_sources(settings: Settings) -> dict[str, str]:
    """{path from the project root: text} for every .py file in the package; skips the test if there is none."""
    if not settings.package.is_dir():
        pytest.skip(f"no package at {settings.package.relative_to(settings.root)}: set package in [tool.atlas-checks]")
    return {str(path.relative_to(settings.root)): path.read_text() for path in sorted(settings.package.rglob("*.py"))}


def tracked_texts(settings: Settings) -> dict[str, str]:
    """{path: text} for each tracked text file in the project; skips the test outside a git repository."""
    listed = subprocess.run(["git", "ls-files", "-z"], cwd=settings.root, capture_output=True, text=True, check=False)
    if listed.returncode != 0:
        pytest.skip(f"{settings.root} is not in a git repository, so there are no tracked files to read")
    texts = {}
    for name in listed.stdout.split("\0"):
        path = settings.root / name
        if not name or Path(name).name in UNSCANNED or path.is_symlink() or not path.is_file():
            continue
        try:
            texts[name] = path.read_text()
        except UnicodeDecodeError:
            continue
    return texts


def check_frozen_dataclasses(settings: Settings) -> list[str]:
    """Every dataclass is `frozen=True, kw_only=True`."""
    return [
        f"{path}: {name}"
        for path, text in package_sources(settings).items()
        for name in rules.unfrozen_dataclasses(text)
    ]


def check_private_module_functions(settings: Settings) -> list[str]:
    """No module-level function's name starts with an underscore."""
    return [
        f"{path}: {name}"
        for path, text in package_sources(settings).items()
        for name in rules.private_module_functions(text)
    ]


def check_only_main_exits(settings: Settings) -> list[str]:
    """Only `main` (and the `__main__` guard) calls `sys.exit` or reads `os.environ` / `os.getenv`."""
    return [
        f"{path}:{line} {name}"
        for path, text in package_sources(settings).items()
        for line, name in rules.calls_outside(text, rules.EXIT_AND_ENVIRONMENT, {settings.main}, main=settings.main)
    ]


def check_only_main_configures_logging(settings: Settings) -> list[str]:
    """Only `main` and the logging set-up function configure logging; every other getLogger takes `__name__`."""
    allowed = {settings.main, settings.logging_setup}
    bad = []
    for path, text in package_sources(settings).items():
        bad += [
            f"{path}:{line} {name}"
            for line, name in rules.calls_outside(text, rules.LOGGING_CONFIG_CALLS, allowed, main=settings.main)
        ]
        bad += [
            f"{path}:{line} getLogger"
            for line in rules.loggers_not_by_module_name(text, logging_setup=settings.logging_setup)
        ]
    return bad


def check_exceptions_derive_from_base(settings: Settings) -> list[str]:
    """Every exception class in the package derives from its base exception. Imports every module to find them.

    Importing every module also shows that none does work at import time, such as reading the environment.
    """
    if settings.base_exception is None:
        pytest.skip("set base-exception in [tool.atlas-checks] to the dotted path of the package's base exception")
    package_sources(settings)  # skips the test when there is no package
    module_name, _, class_name = settings.base_exception.rpartition(".")
    base = getattr(importlib.import_module(module_name), class_name)
    package = importlib.import_module(settings.package.name)
    names = [package.__name__] + [info.name for info in pkgutil.walk_packages(package.__path__, package.__name__ + ".")]
    return [
        f"{name}.{exception}"
        for name in names
        for exception in rules.exceptions_outside_base(importlib.import_module(name), base)
    ]


def check_todos_cite_an_issue(settings: Settings) -> list[str]:
    """Every TODO, FIXME or XXX in a tracked .py file cites an issue (`#43`)."""
    return [
        f"{path}:{line}"
        for path, text in tracked_texts(settings).items()
        if path.endswith(".py")
        for line in rules.todos_without_an_issue(text)
    ]


def check_no_personal_details(settings: Settings) -> list[str]:
    """No tracked file holds a home-directory path or an email address."""
    return [
        f"{path}:{line} {what}"
        for path, text in tracked_texts(settings).items()
        for line, what in rules.personal_details(text)
    ]


RULES: dict[str, Callable[[Settings], list[str]]] = {
    "frozen-dataclasses": check_frozen_dataclasses,
    "no-private-module-functions": check_private_module_functions,
    "only-main-exits": check_only_main_exits,
    "only-main-configures-logging": check_only_main_configures_logging,
    "exceptions-derive-from-base": check_exceptions_derive_from_base,
    "todos-cite-an-issue": check_todos_cite_an_issue,
    "no-personal-details": check_no_personal_details,
}


class RuleItem(pytest.Item):
    """One rule, run as a test: it fails with the list of what breaks the rule."""

    def __init__(self, *, rule: str, settings: Settings, **kwargs: object) -> None:
        super().__init__(**kwargs)
        self.rule = rule
        self.settings = settings
        self.extra_keyword_matches.add("atlas_checks")  # so `pytest -k atlas_checks` selects every check

    def runtest(self) -> None:
        """Skips a rule the project disables; otherwise fails if the rule finds anything."""
        if self.rule in self.settings.disabled:
            pytest.skip(f"disabled in [tool.atlas-checks]: {self.settings.disabled[self.rule]}")
        bad = RULES[self.rule](self.settings)
        if bad:
            pytest.fail(f"{RULES[self.rule].__doc__.splitlines()[0]} These break it:\n" + "\n".join(bad), pytrace=False)

    def reportinfo(self) -> tuple[Path, None, str]:
        """Where pytest says the test is: the project root and the rule's name."""
        return self.path, None, f"atlas-checks::{self.rule}"


@pytest.hookimpl(tryfirst=True)
def pytest_collection_modifyitems(session: pytest.Session, config: pytest.Config, items: list[pytest.Item]) -> None:
    """Adds one test per rule to a whole-suite run. Runs before `-k` and `-m` deselect, so they apply to it."""
    if config.args_source == pytest.Config.ArgsSource.ARGS:
        return
    settings = read_settings(config.rootpath)
    items += [
        RuleItem.from_parent(session, name=rule, nodeid=f"atlas-checks::{rule}", rule=rule, settings=settings)
        for rule in RULES
    ]
