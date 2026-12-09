---
source: scripts/repo/graph_labels.py
source_sha256: d25a2134a4cfb226f41a4ce042d90511fb6fe5ba287ee34ddd2b223f5e76750a
context_sha256: 543cccbf9b8401a07444c713e11f4c0b0cd853cb333c5314b82fa174e3796081
generated_at: 2026-12-09T00:08:17.766406+00:00
model: claude-code:claude-sonnet-5-5
---

# scripts/repo/graph_labels.py

## Purpose
Stamps graphify's community names onto every node of `graph.json`. Graphify keeps the real names in a sidecar (`.graphify_labels.json`), but its `update` path rewrites `graph.json` without them. Most nodes then have no `community_name`, and the few that do carry stale extraction-time hints. This step runs once, right after graphify, so every reader of `graph.json` (e.g. `2brain structure`, the map converter) sees the same names. It uses only the standard library, plus `read_graph_data` from `repo.graph_data`.

## Key elements
- `LABELS_FILENAME` – the sidecar filename, `.graphify_labels.json`. It maps `"<community id>"` to `"<name>"`.
- `StampOutcome` (Enum) – `STAMPED`, `ALREADY_CURRENT`, `NO_GRAPH`, `NO_LABELS`, `INCOMPLETE_LABELS`.
- `Stamp` (frozen dataclass) – holds an `outcome` and a `renamed` count (default 0).
- `read_labels(labels_path)` – returns `{int id: name}`, or `None` if the file is missing, corrupt, unreadable or not a JSON object. It drops entries whose key isn't an integer or whose value isn't a non-empty string.
- `community_ids(nodes)` – the set of integer `community` ids on the nodes. Booleans, missing ids and non-dict nodes are ignored.
- `labels_cover(ids, labels)` – true if the sidecar names every id in `ids`.
- `with_community_names(graph, labels)` – returns a copy of the graph and the number of nodes changed. The sidecar overrides any existing `community_name`. Nodes without a matching community are left as they are. The input is not mutated.
- `stamp_community_names(graph_path, labels_path)` – the entry point. It returns a `Stamp` and only writes the file when something changed.
- `_write_atomically` – writes JSON to a `.tmp` file, then `os.replace`s it over the target. It uses indent 2 and `ensure_ascii=False`.

## Relationships
- `scripts/repo/graph_data.py` – supplies `read_graph_data`, which loads the graph. A `None` result becomes `NO_GRAPH`.
- `scripts/repo/graphify.py` – the upstream step this file follows. This file's docstring says it runs "right after graphify" and repairs the missing names in graphify's output. The provided source has no import linking the two.
- `tests/test_graph_labels.py` – the tests for this module.
- `scripts_repo_graph_labels_py_enum` – the `enum` import, used for `StampOutcome`.
- `scripts_repo_graph_labels_py_path` – the `Path` import, used for the path arguments.

## Notes
- Drift guard: the sidecar is trusted only if it names every community id in the graph. Otherwise the result is `INCOMPLETE_LABELS` and the graph file is left untouched. The reasoning is that no name is better than a wrong one.
- The outcomes are checked in order: `NO_GRAPH`, then `NO_LABELS`, then `INCOMPLETE_LABELS`. If nothing would change, the result is `ALREADY_CURRENT` and no write happens.
- The `.tmp` file sits next to the graph file and is swapped in atomically, so a crash can't leave a half-written graph.
