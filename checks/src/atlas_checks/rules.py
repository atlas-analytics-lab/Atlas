"""The checks themselves: each reads source text (or, for exceptions, a module) and returns what breaks its rule.

None of them reads files or configuration. The pytest plugin, `atlas_checks.plugin`, finds the files and passes
the text in, so each check can also run on a small sample in a test.
"""

import ast
import inspect
import re
from types import ModuleType

LOGGING_CONFIG_CALLS = {"basicConfig", "dictConfig", "fileConfig", "addHandler", "setLevel"}
EXIT_AND_ENVIRONMENT = {"exit", "environ", "getenv"}
TODO = re.compile(r"\b(TODO|FIXME|XXX)\b")
ISSUE = re.compile(r"#\d+")
# A path into someone's home directory, but not a URL segment such as `.../sites/x/home/page.html`.
HOME_PATH = re.compile(r"(?:^|[\s\"'`(=:])(?:/home/\w|/Users/\w|~/)")
EMAIL = re.compile(r"[\w.%+-]+@[\w-]+(?:\.[\w-]+)*\.[a-z]{2,}\b")


def unfrozen_dataclasses(source: str) -> list[str]:
    """The names of the classes in `source` whose @dataclass is not `frozen=True, kw_only=True`."""
    bad = []
    for node in ast.walk(ast.parse(source)):
        if not isinstance(node, ast.ClassDef):
            continue
        for decorator in node.decorator_list:
            call = decorator if isinstance(decorator, ast.Call) else None
            target = call.func if call else decorator
            name = target.attr if isinstance(target, ast.Attribute) else getattr(target, "id", None)
            if name != "dataclass":
                continue
            keywords = {k.arg: k.value for k in call.keywords} if call else {}
            if not all(
                isinstance(keywords.get(k), ast.Constant) and keywords[k].value is True for k in ("frozen", "kw_only")
            ):
                bad.append(node.name)
    return bad


def private_module_functions(source: str) -> list[str]:
    """The module-level functions in `source` whose name starts with an underscore."""
    return [
        node.name
        for node in ast.parse(source).body
        if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef) and node.name.startswith("_")
    ]


def enclosing_functions(tree: ast.AST) -> dict[ast.AST, str | None]:
    """{node: name of the innermost function around it, or None at module level}, for every node in `tree`."""
    owner = {}

    def visit(node: ast.AST, function: str | None) -> None:
        for child in ast.iter_child_nodes(node):
            inner = child.name if isinstance(child, ast.FunctionDef | ast.AsyncFunctionDef) else function
            owner[child] = inner
            visit(child, inner)

    visit(tree, None)
    return owner


def is_main_guard(node: ast.stmt) -> bool:
    """True for `if __name__ == "__main__":`."""
    test = node.test if isinstance(node, ast.If) else None
    return (
        isinstance(test, ast.Compare)
        and isinstance(test.left, ast.Name)
        and test.left.id == "__name__"
        and isinstance(test.comparators[0], ast.Constant)
        and test.comparators[0].value == "__main__"
    )


def attribute_name(node: ast.AST) -> str | None:
    """`exit` for `sys.exit`, `environ` for `os.environ`; None for anything that isn't an attribute or name."""
    if isinstance(node, ast.Attribute):
        return node.attr
    return node.id if isinstance(node, ast.Name) else None


def calls_outside(source: str, names: set[str], allowed: set[str], *, main: str) -> list[tuple[int, str]]:
    """(line, name) for each call of one of `names`, or use of `os.environ`, outside a function in `allowed`.

    A module-level `if __name__ == "__main__":` block counts as the function named `main`.
    """
    tree = ast.parse(source)
    owner = enclosing_functions(tree)
    guarded = {id(n) for guard in tree.body if is_main_guard(guard) for n in ast.walk(guard)}
    bad = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            name = attribute_name(node.func)
        elif isinstance(node, ast.Attribute) and node.attr == "environ":
            name = "environ"
        else:
            continue
        if name in names and owner.get(node) not in allowed and not (main in allowed and id(node) in guarded):
            bad.append((node.lineno, name))
    return sorted(set(bad))


def loggers_not_by_module_name(source: str, *, logging_setup: str) -> list[int]:
    """Lines that call `getLogger` with anything but `__name__`, outside the logging set-up function."""
    tree = ast.parse(source)
    owner = enclosing_functions(tree)
    bad = []
    for node in ast.walk(tree):
        if not (isinstance(node, ast.Call) and attribute_name(node.func) == "getLogger"):
            continue
        by_module = len(node.args) == 1 and isinstance(node.args[0], ast.Name) and node.args[0].id == "__name__"
        if not by_module and owner.get(node) != logging_setup:
            bad.append(node.lineno)
    return bad


def exceptions_outside_base(module: ModuleType, base: type[BaseException]) -> list[str]:
    """The names of the exception classes defined in `module` that don't derive from `base`."""
    return [
        name
        for name, value in inspect.getmembers(module, inspect.isclass)
        if value.__module__ == module.__name__ and issubclass(value, BaseException) and not issubclass(value, base)
    ]


def todos_without_an_issue(text: str) -> list[int]:
    """The line numbers in `text` with a TODO, FIXME or XXX that cites no issue (`#43`)."""
    return [n for n, line in enumerate(text.splitlines(), 1) if TODO.search(line) and not ISSUE.search(line)]


def personal_details(text: str) -> list[tuple[int, str]]:
    """(line number, what) for each home-directory path or email address in `text`."""
    found = []
    for n, line in enumerate(text.splitlines(), 1):
        found += [(n, "home path")] * bool(HOME_PATH.search(line)) + [(n, "email")] * bool(EMAIL.search(line))
    return found
