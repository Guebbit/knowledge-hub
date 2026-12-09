---
source: scripts/repo/graph_map.py
source_sha256: 1e30faae6f7116eefc141afb8cb8c3f2a60c9dfc491180232b0d07ec289fddc7
context_sha256: fd72529b3d73939fafe315403a49d0c4a304bb307df0414b5521c2dbde16af60
generated_at: 2026-12-09T00:08:31.698850+00:00
model: claude-code:claude-sonnet-5-5
---

# scripts/repo/graph_map.py

## Purpose
Converts the repo's module tier and wiki pages into the two inputs Floorplan's builder reads: `architecture.json` (one node per module, claimed by directory glob) and `descriptions/*.json` (one sentence per file). Floorplan already scans imports and symbols itself, so this file supplies only what it can't infer: which directories form modules and what they do. Nothing is invented. A module or file with no summary gets none, and Floorplan falls back to its own generated names. The module is pure, with no file, git or process I/O.

## Key elements
- `to_architecture(project, grouped, summaries, graph, code_files)` builds the `architecture.json` dict. It has the `$schema` marker `floorplan/architecture@1`, the project name, one node per kept module, and extra call edges.
- `to_descriptions(purposes, code_files)` builds `{"files": {path: {"description": ...}}}`. It includes only mapped code files whose purpose yields a non-empty sentence. It writes no `name`, so Floorplan keeps its own.
- `with_repo_name(scan, mount_name, real_name)` returns a copy of Floorplan's scan with `rootName` and matching `repos[].name` entries renamed from the container mount name to the real repo name.
- `first_sentence(text)` strips backticks and `**`, collapses whitespace and cuts at the first sentence end. It truncates to 200 characters with an ellipsis and returns `""` for empty input.
- `_kept_modules` keeps only modules that own at least one file in `code_files`.
- `_node_ids` maps each module directory to a unique, schema-legal id. Slashes become dots, and unsafe characters become `_`. Collisions get a numeric suffix. The id `unassigned` is reserved, and `root` is reserved for the root module.
- `_node` builds one node:
  - The root module (`""`) gets label "Repository root" and paths `["**"]`.
  - Other modules get the directory name as label and the directory path as `paths`.
  - `kind` is `test` under top-level `tests`/`test`/`__tests__`, otherwise `library`.
  - `parent` is the nearest kept ancestor, if any.
  - `summary` is included only when non-empty.
- `_file_edges` emits de-duplicated `calls`/`indirect_call` graphify edges between two different mapped files. It sorts them and caps them at 500.

## Relationships
- Imports `Graph` from `scripts/repo/graph_data.py`. `to_architecture` accepts an optional `Graph` and passes it to `_file_edges`, which uses it to turn node-level call relations into file-level edges. A `graph` of `None` yields no edges.

## Notes
- Only call-like relations become edges. Fuzzy relations (references, semantic similarity) are excluded deliberately so guesses don't appear as confident arrows.
- Edges and descriptions are filtered to `code_files` because edges to unmapped files would make Floorplan's builder reject the file. Modules with no code files are dropped rather than drawn empty.
- `with_repo_name` exists because Floorplan names a repo after its folder, and the container mounts every repo at the same generic path. Renaming the scan avoids changing the mount layout, which keeps the repo read-only.
- Field mapping is documented in `docs/graph-map.md`, per the module docstring.
