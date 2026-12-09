---
source: tests/test_hook.py
source_sha256: d7f7252ec2f16498edb0bc2848e89d9e783cf656157c6d225183bc0def4f35e0
context_sha256: ff1d075b7b96f53fe5bcb1cece3b6c94ffc51ec22da1945e680b8ea7b6645a7a
generated_at: 2026-12-09T00:17:55.301504+00:00
model: claude-code:claude-sonnet-5-5
---

# tests/test_hook.py

## Purpose
Tests for the post-commit staleness hook in `repo.hook`: where it gets installed, and that it never overwrites a foreign hook or hook manager. It uses real git repos (via `git` subprocesses), because `core.hooksPath`, worktrees and file-tracking state can't be faked without one.

## Key elements
- `_git(path, *args)`: runs `git` in `path` with `check=True` and returns the result.
- `_init_repo(path)`: creates a git repo with a user config and one initial commit.
- `_init_husky_repo(path)`: extends `_init_repo` with a Husky v9 layout. It adds `.husky/_/h` and sets `core.hooksPath=.husky/_`.
- `TestHookBodyIsPosix`: checks that `hook_body()` starts with `#!/bin/sh`, has no `[[ `/` ]]` bashisms, passes `sh -n`, and exits 0 when run in a repo with no state file.
- `TestHooksTarget`: checks the `(kind, path)` result of `hooks_target()`.
  - A plain repo gives `"git"` and `.git/hooks/post-commit`.
  - A worktree gives `"git"` and the main repo's `.git/hooks/post-commit`.
  - A Husky `hooksPath` gives `"husky"` and `.husky/post-commit`.
  - An unrecognized in-tree `hooksPath` (e.g. `.githooks`) gives `"foreign"` and `None`.
- `TestInstallHook`: checks the behavior of `install_hook()`.
  - It installs an executable hook in `.git/hooks` when none exists.
  - It leaves an existing foreign `post-commit` untouched and prints "not ours" and "add this to".
  - For Husky with no existing hook, it installs `.husky/post-commit` and adds it to `.git/info/exclude`, so `git status` stays clean.
  - Installing twice leaves one exclude line.
  - A tracked Husky `post-commit` is left alone, even when its content is ours. It prints "tracked".
  - An unrecognized `hooksPath` gets nothing written, and the output says "unrecognized hook manager".
- `TestOfferHook`: checks the behavior of `offer_hook()`.
  - It is silent once our hook is installed.
  - For a foreign hook it prints a note and doesn't prompt, even on a TTY.
  - When not interactive, it points to `2brain hook .`.
  - Setting `repo_hook.HOOK_PROMPT_ENV` to `"0"` silences it.
  - Answering `y` installs the hook.
  - An empty answer doesn't install, and it prints "skipped".

## Relationships
- Imports `hook` from the `repo` package (`scripts/repo.py` is the graph neighbor, and `from repo import hook as repo_hook` is the actual import). It exercises `hook_body`, `hooks_target`, `install_hook`, `offer_hook`, `hook_is_ours` and `HOOK_PROMPT_ENV`.
- The `tests_test_hook_py_path` and `tests_test_hook_py_completedprocess` neighbors correspond to the `Path` and `CompletedProcess` types used in the test helpers' annotations.

## Notes
- Interactive paths are simulated by monkeypatching `sys.stdin.isatty` and `builtins.input`.
- Output assertions match on substrings of the printed messages ("not ours", "add this to", "tracked", "unrecognized hook manager", "skipped"). Changing those messages will break the tests.
- Several tests assert that `git status --porcelain` is empty after install. This guards against the hook showing up as an untracked change in Husky repos.
