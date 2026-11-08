"""
Interactive helpers for the CLI entry points.

Anything that prompts (`input`) or inspects the terminal (`isatty`) lives here,
so the library modules stay free of both and are safe to call from tests,
pipes and CI.
"""

from __future__ import annotations

import sys

from shared.providers import LlmTarget, credential_problem, local_fallback_target
from shared.utils import die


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
    if not sys.stdin.isatty():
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
