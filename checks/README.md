# atlas-checks

Shared code-design checks for Python projects. A project adds the package as a dev dependency and its
`pytest` run gains one test per rule, so projects share the checks instead of copying a test file.
It also holds `ruff-base.toml`, the shared ruff rule set, for the rules ruff can check.

## Install

```bash
uv add --dev "atlas-checks @ git+https://github.com/atlas-analytics-lab/Atlas#subdirectory=checks"
```

pytest finds the plugin through the package's `pytest11` entry point; nothing else is needed. The checks
join a run of the whole suite (`uv run pytest`, `uv run pytest -k frozen`) and are left out of a run of named
files (`uv run pytest tests/test_x.py`). They show as `atlas-checks::<rule>`, and `-k atlas_checks` selects them all. `-p no:atlas_checks` turns the
plugin off for one run.

## Configure

In the project's `pyproject.toml`. Every setting is optional:

```toml
[tool.atlas-checks]
package = "src/chicago_streets"                           # default: src/<project name, - as _>
base-exception = "chicago_streets.errors.ChicagoStreetsError"  # no default: without it that rule is skipped
main = "main"                                             # the entry-point function (default "main")
logging-setup = "configure_logging"                       # the function main calls to set logging up (default)
disable = [
    { rule = "no-personal-details", reason = "the docs quote example addresses" },
]
```

A disabled rule shows as skipped with its reason. A `disable` entry without a reason, an unknown rule or an
unknown setting stops the run. A rule that needs something the project lacks (a base exception, the package
folder, a git repository) is skipped and says what to set.

## Rules

| Rule | Checks | Why |
|---|---|---|
| `frozen-dataclasses` | every `@dataclass` in the package is `frozen=True, kw_only=True` | a function it's passed to can't change it, and a call can't swap two same-typed fields |
| `no-private-module-functions` | no module-level function name starts with `_` | a helper used by one function stays inside it, or is a plain public function; methods may still be `_name` |
| `only-main-exits` | only `main` and the `if __name__ == "__main__":` block call `sys.exit` or read `os.environ` / `os.getenv` | library code raises and takes its settings as arguments, so it can be tested and reused |
| `only-main-configures-logging` | only `main` and `logging-setup` call `basicConfig`, `dictConfig`, `fileConfig`, `addHandler` or `setLevel`; every other `getLogger` takes `__name__` | the program, not a library module, decides where logs go |
| `exceptions-derive-from-base` | every exception class in the package derives from `base-exception` | a caller catches one class whatever module raised; importing every module also shows none does work at import |
| `todos-cite-an-issue` | every `TODO`, `FIXME` or `XXX` in a tracked `.py` file cites an issue (`#43`) | an unfiled TODO is forgotten |
| `no-personal-details` | no tracked file (but `uv.lock`) holds a home-directory path or an email address | a public repo holds nothing personal |

Each rule is a plain function over source text in [`rules.py`](src/atlas_checks/rules.py), with a self-test on
a sample in [`tests/test_rules.py`](tests/test_rules.py). [`plugin.py`](src/atlas_checks/plugin.py) reads the
settings, finds the files and turns each rule into a test.

## Ruff

[`ruff-base.toml`](ruff-base.toml) is the shared rule set, one comment per rule. ruff's `extend` takes a local
path only, not a URL or an installed package, so copy the file into the project's root (next to
`pyproject.toml`, since its per-file globs resolve against its own folder) and extend it:

```toml
[tool.ruff]
extend = "ruff-base.toml"

[tool.ruff.lint.extend-per-file-ignores]   # extend-, or the project's table replaces the base's
"src/my_project/git.py" = ["TID251"]        # this module owns the git interface
```

## Develop

```bash
cd checks
uv run pytest        # the self-tests, the plugin tests, and the checks run on this package itself
uv run ruff check && uv run ruff format --check
```
