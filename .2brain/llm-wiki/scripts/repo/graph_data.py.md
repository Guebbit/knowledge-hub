---
source: scripts/repo/graph_data.py
source_sha256: 314c3463c5c42641d14b527c4b0dbe55087bcaca5422e1592c1d7eec408b0343
context_sha256: 7c3adf573eb8a8f456495684f386442cf2c943783d8ebd19296e0ac48dc01482
generated_at: 2026-12-09T00:08:02.900946+00:00
model: claude-code:claude-sonnet-5-5
---

# scripts/repo/graph_data.py

## Purpose
Single reader for graphify's `graph.json`, shared by everything that needs the graph. It offers two views: raw, defensive primitives (used by `llm_wiki` to build file sets and adjacency) and a typed `Graph` model with labels, communities and relations (used by structural queries). Parsing tolerates key-name differences between graphify versions, and malformed nodes or edges are skipped instead of raising. It uses only the stdlib, so `2brain structure` can run on the host without the container.

## Key elements
- `read_graph_data(graph_path)`: parses `graph.json` into a dict. It returns `None` if the file is missing, is invalid JSON, or isn't a JSON object.
- `node_path(node)`: extracts a repo-relative path from a node of unknown shape. It tries `source_file`, `path`, `file`, `file_path`, `filepath`, `id`, then `name`, in that order.
- `node_id(node)`: extracts the identifier that edges use (`id`, `name`, `path`, `file`).
- `edge_endpoints(edge)`: returns `(source, target)` from `source/target`, `from/to`, or `src/dst` keys.
- `raw_nodes(data)` / `raw_edges(data)`: return the node list (`nodes` or `files`) or the edge list (`edges`, `links` or `relations`), or `[]` if absent or not a list.
- `GraphNode` (frozen dataclass): `id`, `label`, `path`, `community`, `community_name`, `kind`.
- `GraphEdge` (frozen dataclass): `source`, `target`, `relation`.
- `Graph` (frozen dataclass): `nodes` (dict keyed by id) and `edges` (tuple).
- `parse_graph(data)`: builds a `Graph` from parsed JSON.
- `load_model(graph_json)`: `read_graph_data` followed by `parse_graph`. It returns `None` if the file is unreadable.

## Relationships
The header docstring names two consumers:
- `scripts/repo/llm_wiki.py` uses the raw primitives to build file sets and adjacency.
- `scripts/repo/graph_query.py` uses the typed `Graph` for structural queries.

The other neighbors (`graph_labels.py`, `graph_map.py`, `layers.py`, `map_command.py`, `tests/test_graph_map.py`, `tests/test_graph_query.py`) are linked in the dependency graph. This file itself imports only the stdlib.

## Notes
- `node_path` prefers `source_file` over `id`. graphify 0.9.x emits symbol-level nodes whose `id` is a mangled slug rather than a path, and trusting `id` would produce a file set that matches nothing on disk. `id` and `name` come last, as a fallback for older graphs.
- `_parse_node` drops nodes without both an id and a path. It also strips leading `.` and `/` characters from the path with `lstrip("./")`, which would also strip the leading dot of dotfile paths such as `.github/...`. `label` falls back to the id. `community` is kept only if it is an int. `kind` comes from `metadata.kind`.
- `_parse_edge` drops edges where either endpoint isn't a parsed node, so `Graph.edges` never dangles. A missing `relation` becomes `""`.
- Raw nodes may be plain strings, and `node_path` and `node_id` accept them. `_parse_node` requires a dict, so string nodes are dropped from the typed `Graph`.
