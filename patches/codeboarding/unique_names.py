"""Unique component names for CodeBoarding's analysis tree (2brain patch).

Installed into CodeBoarding's venv as ``codeboarding_unique_names`` by
``patches/codeboarding/apply.py`` and called from ``finalize_for_save``.

WHY
────────────────────────────────────────────────────────────────────────────
CodeBoarding treats a component's display name as a unique key — rendered page
filenames, Mermaid node ids, the id→name map behind every relation — but the
names come from the LLM and nothing makes them unique. A child that reuses its
parent's name crashes ``render_docs()`` ("Output filename collision") and
silently merges diagram nodes.

WHAT
────────────────────────────────────────────────────────────────────────────
Two layers, cheapest-to-repair first:

1. ``colliding_names`` backs a details-agent validator, so the model is asked to
   pick a better name before a collision is ever saved.
2. ``enforce_unique_names`` is the guarantee: it runs before the save and
   renames whatever the model still got wrong.

The guarantee renames in place, just before the analysis is saved, so ``analysis.json`` itself
is consistent. The earliest component (ancestors first) keeps its name; later
ones get ``"<name> (<component_id>)"``. Relation endpoint names are re-synced
from their ids afterwards.

Pure duck-typing on ``.name`` / ``.component_id`` / ``.components`` /
``.components_relations`` — no CodeBoarding imports, so host pytest can test it.
"""

from __future__ import annotations

import re
from collections import deque
from collections.abc import Iterable, Iterator
from typing import Any

# Keys that are taken before any component is seen: the root page's filename stem.
RESERVED_KEYS: frozenset[str] = frozenset({"overview"})


def name_key(name: str) -> str:
    """Collision key: CodeBoarding's ``sanitize()`` plus the renderer's casefold."""
    return re.sub(r"\W+", "_", name).casefold()


def colliding_names(names: Iterable[str], parent_name: str | None) -> list[str]:
    """Return the names that reuse the parent's name or repeat an earlier sibling's."""
    taken = {name_key(parent_name)} if parent_name else set()
    clashes: list[str] = []
    for name in names:
        if name_key(name) in taken:
            clashes.append(name)
        taken.add(name_key(name))
    return clashes


def _walk_breadth_first(root: Any, sub_analyses: dict[str, Any]) -> Iterator[Any]:
    """Yield every component, ancestors before descendants, siblings in list order."""
    queue = deque(root.components)
    while queue:
        component = queue.popleft()
        yield component
        children = sub_analyses.get(component.component_id)
        if children is not None:
            queue.extend(children.components)


def _free_name(name: str, component_id: str, taken: set[str]) -> str:
    """Return ``name`` made unique with the component id (plus a counter if needed)."""
    candidate = f"{name} ({component_id})"
    counter = 2
    while name_key(candidate) in taken:
        candidate = f"{name} ({component_id}-{counter})"
        counter += 1
    return candidate


def _rename_collisions(components: Iterable[Any], taken: set[str]) -> int:
    """Rename every component whose key is already taken; return how many changed."""
    renamed = 0
    for component in components:
        if name_key(component.name) in taken:
            component.name = _free_name(component.name, component.component_id, taken)
            renamed += 1
        taken.add(name_key(component.name))
    return renamed


def _sync_relation_names(analyses: Iterable[Any], id_to_name: dict[str, str]) -> None:
    """Point every relation endpoint's name at its component's current name."""
    for analysis in analyses:
        for relation in analysis.components_relations:
            relation.src_name = id_to_name.get(relation.src_id, relation.src_name)
            relation.dst_name = id_to_name.get(relation.dst_id, relation.dst_name)


def enforce_unique_names(root: Any, sub_analyses: dict[str, Any]) -> int:
    """Make every component name unique across the whole tree, in place.

    Returns the number of components renamed. Idempotent: a second call finds
    nothing to change, so filenames stay stable between runs.
    """
    components = list(_walk_breadth_first(root, sub_analyses))
    renamed = _rename_collisions(components, set(RESERVED_KEYS))
    if renamed:
        id_to_name = {c.component_id: c.name for c in components}
        _sync_relation_names([root, *sub_analyses.values()], id_to_name)
    return renamed
