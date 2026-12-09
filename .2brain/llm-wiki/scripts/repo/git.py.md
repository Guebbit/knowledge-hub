---
source: scripts/repo/git.py
source_sha256: 924abca73ba8000852a521bd1a119511b8e779f559de196cd959f1f7e9a343d0
context_sha256: 113cefc76494d7105cb1b810109d48ca57d8f9196ab0ccddb614055c033f8f16
generated_at: 2026-12-09T00:07:55.232185+00:00
model: claude-code:claude-sonnet-5-5
---

# scripts/repo/git.py

## Purpose
Thin wrappers over the `git` CLI, shared by every layer that asks git a question. It centralizes the subprocess call so the capture flags and the convention that a non-zero exit code is an answer, not an error, live in one place.

## Key elements
- `capture(repo_path, args)`: runs `git <args>` with `cwd=repo_path` through `subprocess.run`, using `capture_output=True` and `text=True`. It returns the `CompletedProcess[str]` and does not use `check=True`, so callers read `returncode` themselves.
- `output(repo_path, args)`: returns the stripped stdout of `git <args>`, or `None` if git exits non-zero.
- `in_repo(repo_path)`: returns `True` when `git rev-parse --is-inside-work-tree` outputs `"true"`.
- `resolve_head(repo_path)`: returns the current HEAD commit hash. It returns `""` outside a repo or before the first commit.

## Relationships
- `scripts_repo_git_py_completedprocess` is the graph node for the `CompletedProcess` result type that `capture` returns. `capture` produces it, and `output` reads its `returncode` and `stdout`.
- Within the file, `output` builds on `capture`. `in_repo` and `resolve_head` build on `output`, and `resolve_head` also calls `in_repo`.

## Notes
- Failure is signaled by `None` from `output` and by `""` from `resolve_head`, not by exceptions. A git failure and an empty result can't be told apart in `resolve_head`.
- `capture` has no `check=True`. Use it directly when you need the exit code or stderr. Use `output` when only stdout matters.
