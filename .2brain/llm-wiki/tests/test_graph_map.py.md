---
source: tests/test_graph_map.py
generated_at: 2026-12-09T00:17:22.553433+00:00
model: claude-code:claude-sonnet-5-5
---

# tests/test_graph_map.py

## Purpose
Unit tests for `repo.graph_map`, the pure converter that turns the repo's module tier (grouped files, summaries, and an optional code graph) into the input format Floorplan expects. The tests use in-memory fixtures only.

## Key elements
- `_GROUPED` / `_CODE`: shared fixture. It holds a root module, `src`, `src/internal`, `tests` and `docs`. `_CODE` lists the files Floorplan scanned as code. `docs` has none.
- `_arch(...)` and `_nodes_by_id(...)`: helpers. `_arch` wraps `graph_map.to_architecture("demo", ...)` with overridable defaults. `_nodes_by_id` indexes the resulting nodes by id.
- `TestFirstSentence`: covers `first_sentence`.
  - It cuts at the first full stop.
  - It strips inline Markdown.
  - It does not cut inside dotted names such as `config.json`.
  - It truncates to at most 200 characters with a trailing `…`.
  - It returns an empty string for empty input.
- `TestToArchitecture`: covers `to_architecture` node generation.
  - Modules with no code files are omitted.
  - The root node has `paths == ["**"]` and the label "Repository root".
  - A module is claimed by its directory path.
  - Nested modules get a `parent`, and the parent skips omitted modules.
  - Test trees get `kind: "test"` and others get `library`.
  - `summary` is the first sentence of the summary text, and is present only when one is known.
  - Ids are unique and use only alphanumerics and `_.-`. The `unassigned` module is excluded.
  - An empty input gives no nodes.
- `TestExtraEdges`: builds graphs with `parse_graph`. Only `calls` relations between mapped files become edges, shaped `{"from", "to", "kind": "call", "label": "calls"}`. `imports`, `contains`, `references` and `semantically_similar_to` are not drawn. Edges to files outside the scanned code set are dropped. With no graph there are no edges.
- `TestToDescriptions`: `to_descriptions` produces `{"files": {path: {"description": first sentence}}}`. Blank purposes and unmapped files get no entry.
- `TestWithRepoName`: `with_repo_name(scan, old, new)` renames `rootName` and the matching entry in `repos` only when the old name matches. It does not mutate its input and tolerates a scan with no `repos`.

## Relationships
- Imports `parse_graph` from `repo.graph_data` (`scripts/repo/graph_data.py`). `TestExtraEdges` uses it to build the graph objects passed to `to_architecture`.
- `scripts/repo.py` is a graph neighbor, but this file makes no direct use of it. Only the `repo` package imports appear here.

## Notes
- The tests are pure. They need no filesystem or network, and Floorplan's output is represented by plain dicts.
- Floorplan names a repo after its folder, so `with_repo_name` exists to rename the scan to the real repo name.
