---
source: scripts/shared/cli.py
source_sha256: de317fc429492219d23d362a21bbd584b7c23af200512e57b8780e0d09395af6
context_sha256: a20befe2c16113f323e342f8ebbb678b86a29130f70360c331af09c314b80ef2
generated_at: 2026-12-09T00:13:51.408012+00:00
model: claude-code:claude-sonnet-5-5
---

# scripts/shared/cli.py

## Purpose
Holds the interactive pieces of the CLI entry points: anything that calls `input()` or checks `isatty()`. Keeping them here leaves the library modules free of both, so they stay safe to call from tests, pipes and CI.

## Key elements
- `NONINTERACTIVE_ENV` (`"REPO_NONINTERACTIVE"`): when set to a truthy value (`1`, `true`, `yes`, `on`, case-insensitive), every prompt acts as if there were no terminal and takes its default.
- `decide_can_prompt(env, stdin_is_tty)`: pure rule. It returns `False` if the env switch is truthy. Otherwise it returns `stdin_is_tty`.
- `can_prompt()`: calls `decide_can_prompt` with `os.environ` and `sys.stdin.isatty()`.
- `preflight_credentials(target)`: checks the credential for an `LlmTarget` before a long run and returns the target to use.
  - If `credential_problem(target.provider)` is `None`, it returns the target unchanged.
  - Otherwise it prints a warning. When prompting isn't allowed, it falls back to `local_fallback_target()` without asking.
  - When prompting is allowed, it asks `Use local fallback (...) instead? [Y/n]`. An empty answer, `y` or `yes` switches to the fallback. Any other answer calls `die(problem)`.
  - EOF or Ctrl-C at the prompt also calls `die(problem)`.

## Relationships
- Imports `LlmTarget`, `credential_problem` and `local_fallback_target` from `scripts/shared/providers.py`. These supply the credential check and the fallback target.
- Imports `die` from `scripts/shared/utils.py` to abort with the credential problem message.
- The other listed neighbors (`scripts/main.py`, `scripts/repo.py`, `scripts/repo/hook.py`, `scripts/repo/options.py`, `scripts/repo/scope.py`) are linked in the dependency graph. This file doesn't reference any of them.

## Notes
- `isatty()` alone isn't trusted. The code says podman-compose gives the container a pty with nothing attached, so `input()` would block forever. `REPO_NONINTERACTIVE` is the way around that, and around CI.
- `decide_can_prompt` is separate from `can_prompt` so the rule can be tested without touching the real environment or stdin.
- The `die(...)` calls end `preflight_credentials` without a `return`. This relies on `die` not returning.
