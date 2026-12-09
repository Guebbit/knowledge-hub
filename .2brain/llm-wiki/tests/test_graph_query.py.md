---
source: tests/test_graph_query.py
source_sha256: 051bf7ca68f111b56f657b57565d113264ff9856023e011d32c769c1be6055be
context_sha256: 3f9ca704441d59cf61c74712806f05367d5d7894a7e4e3aaa4718976dd47b1a3
generated_at: 2026-12-09T00:17:39.771411+00:00
model: claude-code:claude-sonnet-5-5
---

# tests/test_graph_query.py

## Purpose
Unit tests for graph parsing (`repo.graph_data`) and the lookup functions in `repo.graph_query`. They run against a small hand-built graph. The `run_structure` CLI entry point in `repo.layers` is also tested.

The fixture graph has files `a.ts`, `b.ts`, `c.ts` and `d.ts`. `a` imports `b`, a `helper()` in `b` calls a `helper()` in `c`, and `d` is isolated. Each file contains its own symbols, and two of those symbols share the label `helper()`. The raw data also includes a link to a nonexistent `ghost` node.

## Key elements
- `_node(...)` and `_RAW`: build the raw graph dict with 7 nodes and 6 links. Nodes carry `source_file`, `community`, `community_name` and `metadata.kind`.
- `graph` fixture: `parse_graph(_RAW)`.
- `TestParseGraph`: checks that labels, communities and relations are kept. It also checks that edges to unknown nodes are dropped, that `load_model` returns `None` for a missing file, and that the `edges` key is accepted in place of `links`.
- `TestResolve`: checks `graph_query.resolve` by id, by file path (all nodes in the file), with a leading `./`, by case-insensitive unique label, and for ambiguous or unknown references. Ambiguous references return candidates and empty nodes.
- `TestOverview`: checks counts (7 nodes, 5 edges, 4 files), communities ordered largest first, `hub_files` counting distinct other connected files, and the empty-graph result.
- `TestFind`: checks matching on label, path or community name, ranking by number of matching words, the `kind` filter, `limit`, and that an empty word list matches nothing.
- `TestShow`: checks `graph_query.show`. For a file it shows only edges leaving the file. For a symbol it groups `out` and `in` edges by relation. It also checks the community size and the `ambiguous` and `not found` error dicts.
- `TestPath`: checks `graph_query.path`. A file-to-file route can pass through symbol-level edges. Each chain step reports `via` and `direction`. Same-file endpoints give a zero-hop path. A missing route returns `found: False`. Ambiguous or unknown endpoints return an `error`.
- `TestRunStructure`: writes the graph JSON to the `GRAPH_JSON` path under `tmp_path`. It checks that `run_structure` prints JSON and returns 0, returns 1 on error answers, raises `UserError` when the graph is missing, and raises `UserError` for a wrong argument count per action (parametrized).
- `TestFindRanksExactNamesFirst`: uses a separate graph to check that `find asyncAction` ranks the file `asyncAction.ts` above the interface `IAsyncAction`. It also checks that an exact label match beats a longer name and that partial matches are still returned.

## Relationships
- `scripts/repo/graph_data.py`: provides `Graph`, `load_model` and `parse_graph`, which build the graphs under test.
- `scripts/repo/layers.py`: provides `run_structure`, which `TestRunStructure` exercises.
- `scripts/shared/utils.py`: provides `UserError`, which the tests expect for a missing graph and bad argument counts.
- `scripts/repo.py`: is a graph neighbor, but the test file shows no direct interaction with it. The imports use the `repo` package name.

## Notes
- Edge count is 5, not 6, because the `ghost` link is dropped. The overview test depends on this.
- `show` on a file reports only edges that leave the file, so `contains` edges are excluded. `path` can still traverse them, and the chain for `a.ts` to `c.ts` includes a `contains` step.
- `hub_files` counts distinct other files, not edges.
- `run_structure` returns exit code 1 when the answer contains an error, and still prints the JSON.
