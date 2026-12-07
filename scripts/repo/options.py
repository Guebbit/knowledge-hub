"""
Run options shared by the wiki, arch and all commands, plus the three choices they
resolve before a run starts: AI target, vault mirroring and which layer targets
to use.
"""

from __future__ import annotations

import os
from dataclasses import dataclass

from repo.injection import AI_TARGETS
from repo.vault import vault_available
from shared import config
from shared.cli import can_prompt
from shared.utils import UserError

# (menu key, target name, label) for the interactive AI-target prompt, in display order.
_AI_TARGET_PROMPT = (
    ("1", "claude", "Claude Code"),
    ("2", "copilot", "GitHub Copilot"),
    ("3", "cursor", "Cursor"),
    ("4", "neutral", "Neutral (local/custom setup, no editor file generation)"),
)

# REPO_MIRROR_VAULT values that force mirroring off / on.
_ENV_FALSE = ("0", "false", "no", "off")
_ENV_TRUE = ("1", "true", "yes", "on")


@dataclass(frozen=True)
class RunOptions:
    """The settings every layer command shares; the LLM target travels separately."""

    ai_target: str
    force_all: bool
    plan_only: bool
    mirror_vault: bool
    # True when the caller asked for mirroring by name, which makes a missing source fatal.
    mirror_explicit: bool


def resolve_mirror_vault(flag: bool | None) -> tuple[bool, bool]:
    """Resolve whether to mirror into the vault; return (mirror, explicit).

    Precedence: an explicit --mirror-vault / --no-mirror-vault always wins, then
    REPO_MIRROR_VAULT in .env, then auto-detection — mirroring is on whenever a
    real vault is present at VAULT_PATH. `explicit` reports whether the caller
    asked for it by name, which decides whether a missing source dir is fatal.
    """
    if flag is not None:
        return flag, True
    env = os.getenv("REPO_MIRROR_VAULT", "").strip().lower()
    if env in _ENV_FALSE:
        return False, True
    if env in _ENV_TRUE:
        return True, True
    return vault_available(config.VAULT_PATH), False


def _validated_ai_target(value: str, source: str) -> str:
    """`value` if it is a known AI target, else a UserError naming where it came from."""
    if value not in AI_TARGETS:
        raise UserError(f"invalid {source} '{value}' (expected one of: {', '.join(AI_TARGETS)})")
    return value


def _prompt_ai_target() -> str:
    """Ask on the terminal which AI target to generate files for, until the answer is valid."""
    print("AI target: select which integration files to generate")
    for key, value, label in _AI_TARGET_PROMPT:
        print(f"  {key}) {label} ({value})")
    max_option = len(_AI_TARGET_PROMPT)
    prompt = f"Select AI target (1-{max_option} or name): "

    while True:
        try:
            choice = input(prompt).strip().lower()
        except (EOFError, KeyboardInterrupt):
            print("\nAI target: no input available, defaulting to neutral")
            return "neutral"
        for key, value, _ in _AI_TARGET_PROMPT:
            if choice in (key, value):
                return value
        print(f"Invalid selection. Choose 1-{max_option} or a target name.")


def resolve_ai_target(cli_target: str | None = None) -> str:
    """Pick the AI target: --ai-target, then REPO_AI_TARGET, then ask (or default to neutral when piped)."""
    if cli_target:
        return _validated_ai_target(cli_target, "--ai-target")

    env_target = (os.getenv("REPO_AI_TARGET") or "").strip().lower()
    if env_target:
        _validated_ai_target(env_target, "REPO_AI_TARGET")
        print(f"AI target: using REPO_AI_TARGET={env_target}")
        return env_target

    if not can_prompt():
        print("AI target: non-interactive session detected, defaulting to neutral (set --ai-target or REPO_AI_TARGET to override)")
        return "neutral"
    return _prompt_ai_target()
