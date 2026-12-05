"""Each check finds every form of what breaks its rule, on a sample."""

import types

from atlas_checks import rules


def test_the_dataclass_check_finds_each_form():
    source = """
import dataclasses
from dataclasses import dataclass
@dataclass
class A: pass
@dataclass(frozen=True)
class B: pass
@dataclasses.dataclass(kw_only=True)
class C: pass
@dataclass(frozen=True, kw_only=True)
class D: pass
"""
    assert rules.unfrozen_dataclasses(source) == ["A", "B", "C"]


def test_the_underscore_check_skips_methods_and_nested_functions():
    source = """
def _helper(): pass
async def _fetch(): pass
def public():
    def _inner(): pass
class A:
    def _method(self): pass
"""
    assert rules.private_module_functions(source) == ["_helper", "_fetch"]


def test_the_main_checks_find_each_form():
    source = """
import logging, os, sys
TOKEN = os.environ["X"]
logger = logging.getLogger(__name__)
other = logging.getLogger("httpx")
def run():
    sys.exit(1)
    os.getenv("Y")
    logging.basicConfig()
def configure_logging():
    logging.getLogger("httpx").setLevel(logging.WARNING)
def main():
    os.environ.get("Z")
    logging.basicConfig()
    return 0
if __name__ == "__main__":
    sys.exit(main())
"""
    exits = rules.calls_outside(source, rules.EXIT_AND_ENVIRONMENT, {"main"}, main="main")
    logging_calls = rules.calls_outside(source, rules.LOGGING_CONFIG_CALLS, {"main", "configure_logging"}, main="main")
    loggers = rules.loggers_not_by_module_name(source, logging_setup="configure_logging")
    assert (exits, logging_calls, loggers) == (
        [(3, "environ"), (7, "exit"), (8, "getenv")],
        [(9, "basicConfig")],
        [5],
    )


def test_the_main_checks_use_the_names_they_are_given():
    source = """
import os, sys
def cli():
    sys.exit(os.getenv("X"))
def main():
    sys.exit(1)
if __name__ == "__main__":
    sys.exit(cli())
"""
    # With `cli` as the entry point, `main` is an ordinary function and the guard counts as `cli`.
    assert rules.calls_outside(source, rules.EXIT_AND_ENVIRONMENT, {"cli"}, main="cli") == [(6, "exit")]


def test_the_exception_check_finds_classes_outside_the_base():
    module = types.ModuleType("sample")
    exec(  # noqa: S102 - builds a module from a fixed sample
        """
class Base(Exception): pass
class Good(Base): pass
class Bad(ValueError): pass
class NotAnError: pass
from json import JSONDecodeError
""",
        module.__dict__,
    )
    assert rules.exceptions_outside_base(module, module.Base) == ["Bad"]


def test_the_todo_check_needs_an_issue_number():
    # Built from parts, so this file doesn't hold what the check looks for.
    todo, fixme = "TO" + "DO", "FIX" + "ME"
    text = f"x = 1  # {todo}: retry\ny = 2  # {todo}(#43): retry\nz = 3  # {fixme} later"
    assert rules.todos_without_an_issue(text) == [1, 3]


def test_the_personal_details_check_finds_paths_and_emails_but_not_urls():
    # Built from parts, so this file doesn't hold what the scan looks for.
    home, tilde, at = "/" + "home", "~" + "/", "@" + "example.com"
    text = f"see {home}/alice/key\nopen {tilde}notes\nhttps://example.org/sites/x{home}/page.html\nmail a.b{at}\n"
    assert rules.personal_details(text) == [(1, "home path"), (2, "home path"), (4, "email")]
