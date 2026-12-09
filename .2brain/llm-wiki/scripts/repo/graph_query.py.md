---
source: scripts/repo/graph_query.py
source_sha256: 5e7e518a10bca1ab1c51c49c355097f5b8bba4f4eaf2b58cdf21254e3abeebef
context_sha256: fd72529b3d73939fafe315403a49d0c4a304bb307df0414b5521c2dbde16af60
generated_at: 2026-12-09T00:08:46.995948+00:00
model: claude-code:claude-sonnet-5-5
---

# scripts/repo/graph_query.py

## Purpose
Structural queries over graphify's graph: `overview`, `find`, `show`, and `path`. Text search can say what something is about but not how X reaches Y, so these lookups let an agent answer that without grepping. Every function is pure over a `Graph` and returns plain dicts, so the CLI can print them as JSON and tests can compare them directly. The module uses only the stdlib, so it runs on the host.

## Key elements
- `overview(graph)`: returns node, edge and file counts, the top 10 communities by size, and the top 10 "hub" files ranked by the number of distinct other files they share an edge with.
- `find(graph, words, kind=None, limit=15)`: scores nodes against case-folded words and returns the best matches first. Score is substring hits in label, path and community name, and an exact match on the label or the label minus its extension counts double. `kind` filters by node kind.
- `show(graph, ref)`: returns a node or file with its community and size, member nodes, and the boundary edges leaving (`out`) and entering (`in`), grouped by relation. For a file path, edges between the file's own symbols are left out.
- `path(graph, ref_a, ref_b)`: returns `found`, `hops`, the files passed through, and the `chain` of steps, or `found: false`.
- `shortest_path(graph, sources, goals)`: BFS over the undirected adjacency that returns a list of `PathStep` or `None`.
- `resolve(graph, ref)`: matches a reference by node id, then file path (a leading `./` is stripped), then case-insensitive exact label. It returns a `Resolution`.
- `Resolution`: a frozen dataclass with either `nodes` (the resolved target) or `candidates` (an ambiguous label).
- `PathStep`: a frozen dataclass holding a node, the relation followed, and the direction (`"out"` or `"in"`).
- `node_dict(node)`: the JSON shape of a node, with id, label, path, kind, community and community_name.
- Internal helpers: `_resolution_error`, `_undirected`, `_community_sizes`, `_file_degrees`, `_match_score`, `_primary`, `_boundary_edges`, `_community_of`, `_unwind`, `_step_dict`, `_files_along`, `_norm`, `_stem`.

## Relationships
Imports `Graph`, `GraphEdge` and `GraphNode` from `scripts/repo/graph_data.py`. That module supplies the data model this file queries: a `Graph` holding nodes keyed by id and a list of edges with `source`, `target` and `relation`, with nodes carrying `path`, `label`, `kind`, `community` and `community_name`. This file does no loading or parsing and only queries a `Graph` it is given.

## Notes
- Errors are returned as dicts, never raised. `{"error": "ambiguous", "ref", "hint", "candidates"}` is returned when a label matches several nodes. `{"error": "not found", "ref"}` is returned when nothing matches.
- A file path resolves to every node in that file. `path` between two files therefore finds the shortest route between any symbol of one and any symbol of the other.
- `show` picks a primary node for a file group. It prefers a node of kind `file`, or one whose label equals the file name.
- Output lists are capped at 25 rows (`_MAX_ROWS`) so that a hub node does not flood a small model context. Overview lists are capped at 10.
- Path search ignores edge direction. The `direction` field on each step records how the edge was actually oriented.
- `find` always returns at least one row if any matches exist, because `limit` is clamped with `max(1, limit)`.
- Resolving by id happens before path and label matching, and the exact id string is used with no normalization.
