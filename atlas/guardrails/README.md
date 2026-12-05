# guardrails

Two PreToolUse hooks on the Bash tool, for projects whose agents commit, push and open pull
requests. Each reads the Bash call from stdin and exits 2, which blocks the call, with the
reason on stderr.

- `no-verify`: blocks `git commit`, `git push` and `git merge` that skip the git hooks
  (`--no-verify`, or commit's `-n` in any short-option cluster). Fix what the hooks report
  instead.
- `merge-on-red`: blocks `gh pr merge` unless `gh pr view --json statusCheckRollup` shows
  every check passed (success, neutral or skipped). It fails closed: no checks yet, a `gh`
  error or unreadable input that mentions a merge all block the merge. A `cd` or `GH_REPO=`
  in the same command line blocks too, since gh could then look at another repo.

Both split the command line on `;`, `&`, `|` and newlines, and ignore comments and heredoc
bodies, so a commit message that mentions `--no-verify` passes. They do not expand `$(...)`,
subshells or `bash -c "..."`: they keep agents that follow the rules on them, they are not a
sandbox. `hooks/_bash.py` holds the shared parsing.

## Use

In Claude Code: `/plugin install guardrails --marketplace atlas-analytics-lab/Atlas`. The hooks need `python3` on the PATH
and, for `merge-on-red`, an authenticated `gh`.

## Tests

```bash
uv run --with pytest pytest atlas/guardrails/tests
```
