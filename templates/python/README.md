# Python project template

A [copier](https://copier.readthedocs.io) template for a new Python project: a uv project in
the src layout with ruff, pyright and pytest, the same checks as pre-commit hooks, and an
optional GitHub Actions workflow. `copier copy` starts a project; `copier update` later pulls
template changes into it.

Copier reads a template's settings from the root of its repo, so Atlas's root
[`copier.yml`](../../copier.yml) only points copier at this folder (`_subdirectory`) and
includes the questions from [`copier.yml`](copier.yml) here. The files a project gets are in
[`template/`](template/).

## Start a project

```bash
uvx copier copy gh:atlas-analytics-lab/Atlas --vcs-ref main my-project
cd my-project
git init
uv sync                          # writes uv.lock: commit it
uv run pre-commit install        # the checks as commit and push hooks
git add -A && git commit -m "Start from the Atlas Python template"
```

`--vcs-ref main` takes the template from `main`; without it copier takes the latest git
tag. Answers can be passed with `-d name=value` and `--defaults` takes the rest, as in
`uvx copier copy gh:atlas-analytics-lab/Atlas --vcs-ref main --defaults -d project_name=my-project my-project`.

## Pull in template changes

From the project's root, with the working tree clean:

```bash
uvx copier update --vcs-ref main --defaults    # --defaults keeps the recorded answers
uv sync                                        # if pyproject.toml changed
```

Copier reads `.copier-answers.yml` for where the template came from and what was answered,
renders the old and new template versions, and applies the difference to the project.
Where the project changed the same lines, it leaves conflict markers to resolve. Leave out
`--defaults` to answer the questions again, or change one with `-d name=value`.

## Questions

| Question | Default | What it does |
|---|---|---|
| `project_name` | (none) | The name in `pyproject.toml` and the README: lowercase letters, digits and dashes. |
| `package_name` | `project_name` with `_` for `-` | The import name: `src/<package_name>/`. |
| `description` | empty | One line for `pyproject.toml`, the README and the package docstring. |
| `python_version` | `3.12` | The lowest supported Python: `requires-python`, ruff's `target-version`, pyright's `pythonVersion` and the CI Python. |
| `coverage_floor` | `90` | `fail_under` in `[tool.coverage.report]`: `pytest --cov` fails below it. |
| `ci` | `true` | Adds `.github/workflows/checks.yml`: the checks and a gitleaks scan of the whole history on every pull request and push to `main`, with each action pinned to a commit. |
| `design_checks` | `false` | Adds `atlas-checks`, the shared design checks from Atlas's `checks/` folder, to the dev group. It needs the pull request that adds `checks/` merged first; until then `uv sync` fails with this on. |

## What a project gets

- `pyproject.toml`: a uv project in the src layout, the dev group (pytest, pytest-cov, ruff,
  pyright, pre-commit), the ruff rule set with banned APIs, pyright's standard mode with
  strict mode's rules on annotations, overrides, unused code and private use as errors, and
  the coverage floor.
- `.pre-commit-config.yaml`: on commit, gitleaks, the JSON hooks, `uv lock --check`,
  `ruff check --fix`, `ruff format` and pyright; on push, pytest.
- `.github/workflows/checks.yml`, if `ci` is on.
- `AGENTS.md`, one line naming the checks, and `CLAUDE.md`, a symlink to it.
- `.gitignore`, `.gitleaksignore`, `README.md`, `src/<package_name>/__init__.py` and
  `py.typed`, and `tests/test_package.py`, one test that imports the package.
- `.copier-answers.yml`, which `copier update` reads. Don't edit it by hand.
