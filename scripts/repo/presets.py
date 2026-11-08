"""
Preset resolution: which (provider, model) a layer runs on.

A preset is a named "provider:model" pair defined in .env (PRESET_<NAME>=...).
Each layer looks one up from --preset first, then its own env var chain, then the
active default.
"""

from __future__ import annotations

import os

from shared import config
from shared.providers import LlmTarget
from shared.utils import UserError

# Per-layer env vars consulted in order when --preset is absent. A layer prefers
# its own preset but falls back to the broader ones, so setting only
# REPO_PRESET_GRAPH still configures every layer.
GRAPH_PRESET_KEYS = ("REPO_PRESET_GRAPH",)
WIKI_PRESET_KEYS = ("REPO_PRESET_WIKI", *GRAPH_PRESET_KEYS)
ARCH_PRESET_KEYS = ("REPO_PRESET_ARCH", *WIKI_PRESET_KEYS)


def resolve_preset(name: str | None, env_keys: tuple[str, ...] = GRAPH_PRESET_KEYS) -> LlmTarget:
    """Resolve the target from --preset, then the first non-empty env var in env_keys, then the default."""
    preset_name = name or next((value for key in env_keys if (value := os.getenv(key, ""))), "")
    preset_name = preset_name.lower()
    if not preset_name:
        return LlmTarget(config.PROVIDER, config.MODEL)
    if preset_name not in config.PRESETS:
        raise UserError(f"preset '{preset_name}' not defined — add PRESET_{preset_name.upper()}=provider:model to .env")
    return LlmTarget(*config.PRESETS[preset_name])
