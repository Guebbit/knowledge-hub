"""
Put graphify's community names onto every node of graph.json.

WHY: graphify keeps the real names in a sidecar (`.graphify_labels.json`). Its
`update` path rewrites graph.json from a fresh AST pass and does not stamp those
names back, so most nodes end up with no `community_name`. The few nodes that
do carry one are LLM-extracted concept/document nodes, whose name is a stale
hint from extraction time ("Project Config & Docs"), not the community's name.

`2brain structure`, the map converter and anything else reading graph.json
sees names only if this step ran. It runs once, right after graphify, so every
reader gets the same answer.

Drift guard: the sidecar is trusted only when it names EVERY community present
in the graph. A missing or stale sidecar leaves graph.json untouched, because
no name is better than a wrong one.

Stdlib only.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from enum import Enum
from pathlib import Path

from repo.graph_data import read_graph_data

# Sidecar graphify writes next to graph.json: {"<community id>": "<name>"}.
LABELS_FILENAME = ".graphify_labels.json"

# Spaces per JSON indent level; graphify writes graph.json indented by 2.
_JSON_INDENT = 2


class StampOutcome(Enum):
    """What `stamp_community_names` did."""

    STAMPED = "stamped"
    ALREADY_CURRENT = "already-current"
    NO_GRAPH = "no-graph"
    NO_LABELS = "no-labels"
    INCOMPLETE_LABELS = "incomplete-labels"


@dataclass(frozen=True)
class Stamp:
    """The outcome of one stamping run and how many nodes got a new name."""

    outcome: StampOutcome
    renamed: int = 0


def read_labels(labels_path: Path) -> dict[int, str] | None:
    """The sidecar as {community id: name}, or None when missing, corrupt or not an object.

    Entries whose key is not an integer or whose value is not a non-empty
    string are dropped, so a half-written file cannot inject garbage names.
    """
    if not labels_path.is_file():
        return None
    try:
        raw = json.loads(labels_path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return None
    if not isinstance(raw, dict):
        return None
    return {int(key): name for key, name in raw.items() if _is_int_key(key) and isinstance(name, str) and name}


def _is_int_key(key: object) -> bool:
    """True when `key` reads as an integer community id."""
    try:
        int(str(key))
    except ValueError:
        return False
    return True


def community_ids(nodes: list[object]) -> set[int]:
    """Every integer community id carried by the nodes (bools and missing ids are ignored)."""
    return {
        node["community"]
        for node in nodes
        if isinstance(node, dict) and isinstance(node.get("community"), int) and not isinstance(node["community"], bool)
    }


def labels_cover(ids: set[int], labels: dict[int, str]) -> bool:
    """True when the sidecar names every community id in `ids`."""
    return ids <= labels.keys()


def with_community_names(graph: dict[str, object], labels: dict[int, str]) -> tuple[dict[str, object], int]:
    """A copy of `graph` whose nodes carry the sidecar's name, plus how many nodes changed.

    The sidecar wins over any name already on a node: names left by extraction
    are hints and disagree with the clustering. Nodes without a community are
    left as they are. The input is not modified.
    """
    renamed = 0
    nodes: list[object] = []
    for node in graph.get("nodes") or []:
        name = labels.get(node.get("community")) if isinstance(node, dict) else None
        if name is not None and node.get("community_name") != name:
            node = {**node, "community_name": name}
            renamed += 1
        nodes.append(node)
    return {**graph, "nodes": nodes}, renamed


def _write_atomically(path: Path, data: dict[str, object]) -> None:
    """Write `data` as JSON to `path` through a temp file, so a crash never leaves half a graph."""
    temp = path.with_name(path.name + ".tmp")
    temp.write_text(json.dumps(data, indent=_JSON_INDENT, ensure_ascii=False), encoding="utf-8")
    # os.replace: atomic rename over the target on every platform.
    # https://docs.python.org/3/library/os.html#os.replace
    os.replace(temp, path)


def stamp_community_names(graph_path: Path, labels_path: Path) -> Stamp:
    """Copy the sidecar's community names into graph.json, if the sidecar can be trusted."""
    graph = read_graph_data(graph_path)
    if graph is None:
        return Stamp(StampOutcome.NO_GRAPH)
    labels = read_labels(labels_path)
    if labels is None:
        return Stamp(StampOutcome.NO_LABELS)
    if not labels_cover(community_ids(graph.get("nodes") or []), labels):
        return Stamp(StampOutcome.INCOMPLETE_LABELS)
    named, renamed = with_community_names(graph, labels)
    if renamed == 0:
        return Stamp(StampOutcome.ALREADY_CURRENT)
    _write_atomically(graph_path, named)
    return Stamp(StampOutcome.STAMPED, renamed)
