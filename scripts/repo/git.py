"""
Thin wrappers over the `git` CLI, shared by every layer that asks git a question.

One place for the subprocess call so the capture flags and the "exit code is not
an error, it is an answer" convention live once.
"""

from __future__ import annotations

import subprocess


def capture(repo_path: str, args: list[str]) -> subprocess.CompletedProcess[str]:
    """Run `git <args>` in repo_path and return the finished process.

    subprocess.run: capture_output=True collects stdout/stderr instead of
    inheriting them; text=True decodes to str. No check=True — callers read
    returncode because many git questions answer through it.
    https://docs.python.org/3/library/subprocess.html#subprocess.run
    """
    return subprocess.run(["git", *args], cwd=repo_path, capture_output=True, text=True)


def output(repo_path: str, args: list[str]) -> str | None:
    """Stripped stdout of `git <args>`, or None when git exits non-zero."""
    result = capture(repo_path, args)
    if result.returncode != 0:
        return None
    return result.stdout.strip()


def in_repo(repo_path: str) -> bool:
    """True when repo_path is inside a git working tree."""
    return output(repo_path, ["rev-parse", "--is-inside-work-tree"]) == "true"


def resolve_head(repo_path: str) -> str:
    """Current HEAD commit, or "" outside a repo or before the first commit."""
    if not in_repo(repo_path):
        return ""
    return output(repo_path, ["rev-parse", "HEAD"]) or ""
