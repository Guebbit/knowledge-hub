"""
Structural queries over graphify's graph: overview, find, show, path.

WHY: text search answers "what is this about". It cannot answer "how does X
reach Y". These four lookups give an agent that, without grepping.

Every function is pure over a `Graph` (repo/graph_data.py) and returns plain
dicts, so the CLI can print them as JSON and tests can compare them directly.
An error is a dict with an `error` key, never an exception: an agent reading
the output gets the reason in the same format as an answer.

Stdlib only, so it runs on the host like `2brain query`.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from pathlib import PurePosixPath

from repo.graph_data import Graph, GraphEdge, GraphNode

# Rows per list in an answer. Output is read by a model with a small context,
# so a hub node must not dump hundreds of neighbours.
_MAX_ROWS = 25

# Communities and hub files listed by `overview`.
_OVERVIEW_TOP = 10


@dataclass(frozen=True)
class Resolution:
    """What a user-typed reference matched: one target, an ambiguity, or nothing."""

    # The nodes the reference stands for. A file path stands for every node in
    # that file; an id or a unique label for exactly one.
    nodes: tuple[GraphNode, ...] = ()
    # Several different nodes share the label: the caller must pick one.
    candidates: tuple[GraphNode, ...] = ()


@dataclass(frozen=True)
class PathStep:
    """One node on a path, and the edge that was followed to reach it (None for the first)."""

    node: GraphNode
    relation: str | None
    # "out" when the edge points from the previous node to this one, "in" when against it.
    direction: str | None


def node_dict(node: GraphNode) -> dict[str, object]:
    """The JSON shape of one node."""
    return {
        "id": node.id,
        "label": node.label,
        "path": node.path,
        "kind": node.kind,
        "community": node.community,
        "community_name": node.community_name,
    }


def _norm(ref: str) -> str:
    """A path-like reference without a leading ./ so it matches graph paths."""
    return ref.strip().lstrip("./")


def resolve(graph: Graph, ref: str) -> Resolution:
    """Match a reference by node id, then file path, then exact label (case-insensitive)."""
    if ref in graph.nodes:
        return Resolution(nodes=(graph.nodes[ref],))
    path = _norm(ref)
    in_file = tuple(n for n in graph.nodes.values() if n.path == path)
    if in_file:
        return Resolution(nodes=in_file)
    labelled = tuple(n for n in graph.nodes.values() if n.label.casefold() == ref.strip().casefold())
    if len(labelled) == 1:
        return Resolution(nodes=labelled)
    return Resolution(candidates=labelled[:_MAX_ROWS])


def _resolution_error(ref: str, resolution: Resolution) -> dict[str, object] | None:
    """The error answer for an unusable reference, or None when it resolved."""
    if resolution.nodes:
        return None
    if resolution.candidates:
        return {
            "error": "ambiguous",
            "ref": ref,
            "hint": "use a node id or a file path",
            "candidates": [node_dict(n) for n in resolution.candidates],
        }
    return {"error": "not found", "ref": ref}


def _undirected(graph: Graph) -> dict[str, list[tuple[str, GraphEdge]]]:
    """Node id → [(neighbour id, edge)], each edge listed from both ends."""
    adjacency: dict[str, list[tuple[str, GraphEdge]]] = {}
    for edge in graph.edges:
        adjacency.setdefault(edge.source, []).append((edge.target, edge))
        adjacency.setdefault(edge.target, []).append((edge.source, edge))
    return adjacency


def _community_sizes(graph: Graph) -> list[dict[str, object]]:
    """Communities by node count, largest first."""
    sizes: dict[tuple[int | None, str], int] = {}
    for node in graph.nodes.values():
        key = (node.community, node.community_name)
        sizes[key] = sizes.get(key, 0) + 1
    ranked = sorted(sizes.items(), key=lambda item: (-item[1], str(item[0][0])))
    return [{"id": cid, "name": name, "size": size} for (cid, name), size in ranked[:_OVERVIEW_TOP]]


def _file_degrees(graph: Graph) -> dict[str, int]:
    """File path → number of distinct other files it shares an edge with."""
    neighbours: dict[str, set[str]] = {}
    for edge in graph.edges:
        a, b = graph.nodes[edge.source].path, graph.nodes[edge.target].path
        if a != b:
            neighbours.setdefault(a, set()).add(b)
            neighbours.setdefault(b, set()).add(a)
    return {path: len(others) for path, others in neighbours.items()}


def overview(graph: Graph) -> dict[str, object]:
    """Counts, the biggest communities, and the most-connected files."""
    degrees = _file_degrees(graph)
    hubs = sorted(degrees.items(), key=lambda item: (-item[1], item[0]))[:_OVERVIEW_TOP]
    return {
        "nodes": len(graph.nodes),
        "edges": len(graph.edges),
        "files": len({n.path for n in graph.nodes.values()}),
        "communities": _community_sizes(graph),
        "hub_files": [{"path": path, "connected_files": count} for path, count in hubs],
    }


def _stem(name: str) -> str:
    """A name without its file extension, case-folded: `asyncAction.ts` → `asyncaction`."""
    return PurePosixPath(name).stem.casefold()


def _match_score(node: GraphNode, words: list[str]) -> int:
    """Relevance of a node to the words: substring hits, doubled for an exact name match.

    An exact match is a word equal to the whole label or to the label minus its
    extension. Without it, `asyncAction` ranks the interface `IAsyncAction`
    (alphabetically first) above the file `asyncAction.ts` it was looking for.
    """
    haystack = f"{node.label} {node.path} {node.community_name}".casefold()
    names = {node.label.casefold(), _stem(node.label)}
    return sum((word in haystack) + 2 * (word in names) for word in words)


def find(graph: Graph, words: list[str], kind: str | None = None, limit: int = 15) -> dict[str, object]:
    """Nodes matching any word, best match first; `kind` keeps only that node kind."""
    lowered = [w.casefold() for w in words if w.strip()]
    scored = [(_match_score(n, lowered), n) for n in graph.nodes.values() if kind is None or n.kind == kind]
    hits = sorted(((s, n) for s, n in scored if s > 0), key=lambda item: (-item[0], item[1].label, item[1].id))
    return {"words": lowered, "matches": [node_dict(n) for _, n in hits[: max(1, limit)]]}


def _primary(nodes: tuple[GraphNode, ...]) -> GraphNode:
    """The node that represents a group: the file node when there is one."""
    for node in nodes:
        if node.kind == "file" or node.label == PurePosixPath(node.path).name:
            return node
    return nodes[0]


def _boundary_edges(graph: Graph, group: set[str]) -> tuple[dict[str, list], dict[str, list]]:
    """(outgoing, incoming) edges crossing the group's border, grouped by relation."""
    outgoing: dict[str, list] = {}
    incoming: dict[str, list] = {}
    for edge in graph.edges:
        src_in, dst_in = edge.source in group, edge.target in group
        if src_in == dst_in:
            continue
        bucket, other = (outgoing, edge.target) if src_in else (incoming, edge.source)
        rows = bucket.setdefault(edge.relation or "(none)", [])
        if len(rows) < _MAX_ROWS:
            rows.append(node_dict(graph.nodes[other]))
    return outgoing, incoming


def _community_of(graph: Graph, node: GraphNode) -> dict[str, object]:
    """The node's community with its size."""
    size = sum(1 for n in graph.nodes.values() if n.community == node.community)
    return {"id": node.community, "name": node.community_name, "size": size}


def show(graph: Graph, ref: str) -> dict[str, object]:
    """One node or file: its community and the edges leaving or entering it, by relation.

    A file path is shown as a whole: edges between its own symbols are left
    out, so what remains is how the file connects to the rest.
    """
    resolution = resolve(graph, ref)
    error = _resolution_error(ref, resolution)
    if error:
        return error
    primary = _primary(resolution.nodes)
    outgoing, incoming = _boundary_edges(graph, {n.id for n in resolution.nodes})
    return {
        "node": node_dict(primary),
        "members": [node_dict(n) for n in resolution.nodes if n.id != primary.id][:_MAX_ROWS],
        "community": _community_of(graph, primary),
        "out": outgoing,
        "in": incoming,
    }


def shortest_path(graph: Graph, sources: set[str], goals: set[str]) -> list[PathStep] | None:
    """Fewest-edge route from any source node to any goal node, edges taken either way; None if unconnected."""
    adjacency = _undirected(graph)
    came_from: dict[str, tuple[str, GraphEdge] | None] = {s: None for s in sources}
    queue = deque(sources)
    while queue:
        current = queue.popleft()
        if current in goals:
            return _unwind(graph, came_from, current)
        for neighbour, edge in adjacency.get(current, []):
            if neighbour not in came_from:
                came_from[neighbour] = (current, edge)
                queue.append(neighbour)
    return None


def _unwind(graph: Graph, came_from: dict[str, tuple[str, GraphEdge] | None], end: str) -> list[PathStep]:
    """Rebuild the route to `end` from the BFS parent map, first step first."""
    steps: list[PathStep] = []
    current: str | None = end
    while current is not None:
        link = came_from[current]
        if link is None:
            steps.append(PathStep(graph.nodes[current], None, None))
            break
        previous, edge = link
        steps.append(PathStep(graph.nodes[current], edge.relation, "out" if edge.source == previous else "in"))
        current = previous
    steps.reverse()
    return steps


def _step_dict(step: PathStep) -> dict[str, object]:
    """The JSON shape of one path step."""
    return {"node": node_dict(step.node), "via": step.relation, "direction": step.direction}


def _files_along(steps: list[PathStep]) -> list[str]:
    """The files the path passes through, in order, without consecutive repeats."""
    files: list[str] = []
    for step in steps:
        if not files or files[-1] != step.node.path:
            files.append(step.node.path)
    return files


def path(graph: Graph, ref_a: str, ref_b: str) -> dict[str, object]:
    """How `ref_a` reaches `ref_b`: the chain of nodes and edges, or found=false.

    A file reference stands for every node in that file, so "file A to file B"
    means the shortest route between any symbol of one and any of the other.
    """
    resolved = [(ref, resolve(graph, ref)) for ref in (ref_a, ref_b)]
    for ref, resolution in resolved:
        error = _resolution_error(ref, resolution)
        if error:
            return error
    sources, goals = ({n.id for n in r.nodes} for _, r in resolved)
    steps = shortest_path(graph, sources, goals)
    if steps is None:
        return {"found": False, "from": ref_a, "to": ref_b}
    return {
        "found": True,
        "from": ref_a,
        "to": ref_b,
        "hops": len(steps) - 1,
        "files": _files_along(steps),
        "chain": [_step_dict(s) for s in steps],
    }
