"""
Interactive helpers for the CLI entry points.

Anything that prompts (`input`) or inspects the terminal (`isatty`) lives here,
so the library modules stay free of both and are safe to call from tests,
pipes and CI.
"""

from __future__ import annotations

import os
import sys
from collections.abc import Mapping

from shared.providers import LlmTarget, credential_problem, local_fallback_target
from shared.utils import die

# Setting this to a truthy value makes every prompt behave exactly as if there
# were no terminal: each takes its documented default instead of asking.
NONINTERACTIVE_ENV = "REPO_NONINTERACTIVE"

# Values of NONINTERACTIVE_ENV that switch prompting off.
_TRUTHY = ("1", "true", "yes", "on")


def decide_can_prompt(env: Mapping[str, str], stdin_is_tty: bool) -> bool:
    """Pure rule: prompt only on a real terminal, and only when not told to stay quiet.

    isatty() alone cannot be trusted: podman-compose hands the container a pty
    with nothing attached, so an `input()` there blocks forever. The explicit
    switch is the way out for that and for CI.
    """
    if env.get(NONINTERACTIVE_ENV, "").strip().lower() in _TRUTHY:
        return False
    return stdin_is_tty


def can_prompt() -> bool:
    """True when this process may ask the user a question; see `decide_can_prompt`."""
    return decide_can_prompt(os.environ, sys.stdin.isatty())


def preflight_credentials(target: LlmTarget) -> LlmTarget:
    """Check `target`'s credential before a long run; offer the local fallback if it is missing.

    Cheaper than discovering a missing key on the first LLM call of a ten-minute
    run. Non-interactive sessions fall back without asking; declining dies with
    the reason. Returns the target to actually use.
    """
    problem = credential_problem(target.provider)
    if problem is None:
        return target

    fallback = local_fallback_target()
    label = f"{fallback.provider}:{fallback.model}"
    print(f"\nWarning  : {problem}")
    if not can_prompt():
        print(f"Auto     : falling back to {label}")
        return fallback
    try:
        answer = input(f"Use local fallback ({label}) instead? [Y/n] ").strip().lower()
    except (EOFError, KeyboardInterrupt):
        print()
        die(problem)
    if answer in ("", "y", "yes"):
        print(f"Switched : using {label}")
        return fallback
    die(problem)
