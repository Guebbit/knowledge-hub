"""
Tell the user when a local model is too small for the wiki to be trusted.

WHY: a small model invents symbols and relationships far more often, and the
validator can only send a page back once. A warning up front is cheaper than a
wiki full of flagged pages.

Size comes from the model name only (`qwen3:8b`, `llama3.1:70b`). A name with
no size in it says nothing, so it gets no warning.
"""

from __future__ import annotations

import re

from shared.providers import LlmTarget

# Local models below this many billion parameters get the warning.
# 14B is the smallest size the wiki checks have held up on; below it the
# invented-symbol rate climbs fast.
WEAK_MODEL_BELOW_BILLIONS = 14.0

# The only provider whose model names carry a parameter count we can trust.
_LOCAL_PROVIDER = "ollama"

# Mixture-of-experts names: `8x7b` is eight experts of 7B, so ~56B in total.
# The lookbehind keeps a size from matching inside another token (`a3b`, `1.5b`).
_MOE_SIZE = re.compile(r"(?<![\w.])(\d+)x(\d+(?:\.\d+)?)b(?![a-z])")

# Dense names: `8b`, `27b`, `0.5b`, `70B`.
_DENSE_SIZE = re.compile(r"(?<![\w.])(\d+(?:\.\d+)?)b(?![a-z])")


def parse_param_billions(model: str) -> float | None:
    """Billions of parameters named in `model`, or None when the name has no size."""
    name = model.lower()
    experts = _MOE_SIZE.search(name)
    if experts:
        return int(experts.group(1)) * float(experts.group(2))
    dense = _DENSE_SIZE.search(name)
    return float(dense.group(1)) if dense else None


def is_weak_model(target: LlmTarget) -> bool:
    """True for a local model whose named size is below `WEAK_MODEL_BELOW_BILLIONS`."""
    if target.provider != _LOCAL_PROVIDER:
        return False
    size = parse_param_billions(target.model)
    return size is not None and size < WEAK_MODEL_BELOW_BILLIONS


def weak_model_warning(target: LlmTarget) -> str | None:
    """The warning text for a weak local model, or None when there is nothing to say."""
    if not is_weak_model(target):
        return None
    floor = f"{WEAK_MODEL_BELOW_BILLIONS:g}B"
    return (
        f"{target.model} is a small model. Small models invent more symbols and relationships, "
        f"so the wiki quality drops. A {floor}+ model is recommended."
    )
