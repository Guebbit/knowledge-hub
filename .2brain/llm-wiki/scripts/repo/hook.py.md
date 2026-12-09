---
source: scripts/repo/hook.py
source_sha256: fb4c931082028a2a78609d907211d65d5973a5a846663ff5f407ca23492d2e8d
context_sha256: 0eabb5f1eee2ff363a62571b72141dc823f8766f82898441176804599f9aa52c
generated_at: 2026-12-09T00:09:22.884758+00:00
model: claude-code:claude-sonnet-5-5
---

# scripts/repo/hook.py

## Purpose
Implements the `2brain hook` command and the end-of-run install offer for a post-commit "staleness" hook. The hook prints a warning when the generated `.2brain/` artifacts have fallen behind the code. It never blocks or alters a commit, and it never overwrites a hook file it didn't write.

## Key elements
- `HOOK_PROMPT_ENV` (`REPO_HOOK_PROMPT`): setting it to `0` stops `offer_hook` from asking.
- `hook_body()`: builds the POSIX-sh hook script.
  - The script starts with the `# 2brain:start` marker and ends with `# 2brain:end`.
  - At commit time it finds the repo root and reads the `head` commit from the state file.
  - It counts files changed since that commit, using `STALE_EXCLUDES` as pathspec excludes.
  - It warns on stderr when the count reaches the threshold.
  - The threshold is baked in at install time via `resolve_threshold()`.
  - If `REPO_WIKI_AUTO=1` was set at install time, the script also runs `2brain wiki` after a commit that changed files.
- `hook_is_ours(path)`: true if the file exists and contains the marker.
- `hooks_target(repo_path)`: classifies where the hook belongs and returns `(kind, path)`.
  - It uses `git rev-parse --git-path hooks` and `core.hooksPath`.
  - `"git"`: git's own hooks dir, or a `core.hooksPath` outside the working tree.
  - `"husky"`: a Husky v9 `_` dir containing `h`. The hook goes in the parent dir's `post-commit`.
  - `"foreign"`: an unknown hook manager inside the working tree. The path is `None`.
- `_hook_decision()`: returns `(action, path, kind, reason)`.
  - `action` is `write` or `note`.
  - `note` reasons are `manager`, `foreign` and `tracked`.
- `_print_hook_note()`: prints why nothing was written, followed by the hook body so the user can paste it by hand.
- `install_hook(repo_path)`: the `2brain hook` implementation.
  - It raises `UserError` outside a git repo.
  - It writes the hook with mode `0755`.
  - For an untracked Husky hook, it adds the path to `<common-git-dir>/info/exclude`.
  - It prints the threshold and the wiki auto-refresh status.
- `_add_to_info_exclude()`: appends a pattern to `info/exclude` once.
- `_git_common_dir()`, `_is_tracked()`, `_display_hook_path()`: small git and path helpers.
- `offer_hook(repo_path)`: end-of-run prompt.
  - It returns silently outside a git repo or when `REPO_HOOK_PROMPT=0`.
  - It prints the manual note for a `note` decision.
  - It returns if the hook already exists.
  - If it can't prompt, it prints a hint to run `2brain hook .`.
  - Otherwise it asks `[y/N]` and calls `install_hook` on yes.

## Relationships
- `scripts/repo/state.py`: supplies `STALE_EXCLUDES`, `STATE_FILE_SUBPATH` (the state file the hook reads) and `resolve_threshold()`.
- `scripts/shared/cli.py`: `can_prompt()` decides whether `offer_hook` may ask interactively.
- `scripts/shared/utils.py`: `UserError` is raised by `install_hook`.
- `scripts/repo.py` and `scripts/repo/commands.py` are the likely callers of `install_hook` and `offer_hook`, but the call sites aren't visible in this file.

## Notes
- `_hook_decision` is shared by `install_hook` and `offer_hook`, so the prompt never offers an install that `2brain hook` would refuse.
- The hook body must stay POSIX `sh`. Husky runs hooks with `sh -e`, so there is no `[[ ]]`. The f-string doubles braces such as `{{commit}}` for that reason.
- The threshold and the wiki auto-refresh flag are fixed when the hook is installed. Re-run `2brain hook` to change them.
- A Husky hook that is ours but tracked in git is left untouched, because rewriting it would dirty the user's repo.
- `offer_hook` assumes that if `action == "write"` and the path exists, the existing hook is already ours.
