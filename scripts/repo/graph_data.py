"""
Reading graphify's graph.json, shared by everything that needs the graph.

One reader, two shapes:
- the raw primitives (`read_graph_data`, `node_path`, `node_id`, `edge_endpoints`)
  that llm_wiki builds file sets and adjacency from
- `Graph`, a typed model keeping labels, communities and relations, for the
  structural queries (repo/graph_query.py)

Parsing is defensive: key names vary across graphify versions, and a node or
edge of an unknown shape is skipped rather than failing the read.

Stdlib only, so `2brain structure` can run on the host without the container.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path


def read_graph_data(graph_path: Path) -> dict[str, object] | None:
    """graph.json parsed as an object, or None when missing, corrupt, or not an object."""
    if not graph_path.exists():
        return None
    try:
        data = json.loads(graph_path.read_text(encoding="utf-8", errors="replace"))
    except json.JSONDecodeError:
        return None
    return data if isinstance(data, dict) else None


def node_path(node: object) -> str | None:
    """Extract a repo-relative file path from a graph node of unknown shape.

    `source_file` comes first: graphify 0.9.x emits symbol-level nodes whose
    `id` is a mangled slug ("husky_applypatch_msg"), not a path — trusting `id`
    there yields a file set that matches nothing on disk. `id`/`name` stay last
    for older graphs whose nodes carried the path in one of those keys.
    """
    if isinstance(node, str):
        return node
    if not isinstance(node, dict):
        return None
    for key in ("source_file", "path", "file", "file_path", "filepath", "id", "name"):
        value = node.get(key)
        if isinstance(value, str) and value:
            return value
    return None


def node_id(node: object) -> str | None:
    """Extract the identifier that graph edges use to reference this node."""
    if isinstance(node, str):
        return node
    if not isinstance(node, dict):
        return None
    for key in ("id", "name", "path", "file"):
        value = node.get(key)
        if isinstance(value, str) and value:
            return value
    return None


def edge_endpoints(edge: object) -> tuple[str, str] | None:
    """Extract (source, target) node identifiers from a graph edge of unknown shape."""
    if not isinstance(edge, dict):
        return None
    for src_key, dst_key in (("source", "target"), ("from", "to"), ("src", "dst")):
        src = edge.get(src_key)
        dst = edge.get(dst_key)
        if isinstance(src, str) and isinstance(dst, str) and src and dst:
            return src, dst
    return None


def raw_edges(data: dict[str, object]) -> list[object]:
    """The edge list, under whichever key this graphify version used."""
    found = data.get("edges") or data.get("links") or data.get("relations") or []
    return found if isinstance(found, list) else []


def raw_nodes(data: dict[str, object]) -> list[object]:
    """The node list, under whichever key this graphify version used."""
    found = data.get("nodes") or data.get("files") or []
    return found if isinstance(found, list) else []


@dataclass(frozen=True)
class GraphNode:
    """One graph node: a file, or a symbol inside one."""

    id: str
    label: str
    path: str
    # graphify's cluster number and its human name; "" when the graph has none.
    community: int | None
    community_name: str
    # graphify's `metadata.kind` (file, function, class, ...); "" when absent.
    kind: str


@dataclass(frozen=True)
class GraphEdge:
    """A directed edge between two node ids, labelled with graphify's relation."""

    source: str
    target: str
    relation: str


@dataclass(frozen=True)
class Graph:
    """The whole graph: nodes keyed by id, and the edges whose endpoints both exist."""

    nodes: dict[str, GraphNode]
    edges: tuple[GraphEdge, ...]


def _parse_node(raw: object) -> GraphNode | None:
    """A GraphNode from a raw node, or None when it has no id or path."""
    ident, path = node_id(raw), node_path(raw)
    if not ident or not path or not isinstance(raw, dict):
        return None
    metadata = raw.get("metadata")
    kind = metadata.get("kind") if isinstance(metadata, dict) else ""
    community = raw.get("community")
    name = raw.get("community_name")
    label = raw.get("label")
    return GraphNode(
        id=ident,
        label=label if isinstance(label, str) and label else ident,
        path=path.lstrip("./"),
        community=community if isinstance(community, int) else None,
        community_name=name if isinstance(name, str) else "",
        kind=kind if isinstance(kind, str) else "",
    )


def _parse_edge(raw: object, nodes: dict[str, GraphNode]) -> GraphEdge | None:
    """A GraphEdge from a raw edge, or None when an endpoint is not a known node."""
    endpoints = edge_endpoints(raw)
    if endpoints is None or endpoints[0] not in nodes or endpoints[1] not in nodes:
        return None
    relation = raw.get("relation") if isinstance(raw, dict) else None
    return GraphEdge(endpoints[0], endpoints[1], relation if isinstance(relation, str) else "")


def parse_graph(data: dict[str, object]) -> Graph:
    """The typed graph from parsed graph.json."""
    parsed = (_parse_node(raw) for raw in raw_nodes(data))
    nodes = {node.id: node for node in parsed if node is not None}
    edges = (_parse_edge(raw, nodes) for raw in raw_edges(data))
    return Graph(nodes, tuple(edge for edge in edges if edge is not None))


def load_model(graph_json: Path) -> Graph | None:
    """The typed graph from a graph.json file, or None when it is missing or unreadable."""
    data = read_graph_data(graph_json)
    return None if data is None else parse_graph(data)
