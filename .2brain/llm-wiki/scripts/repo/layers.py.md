---
source: scripts/repo/layers.py
generated_at: 2026-12-09T00:10:35.319763+00:00
model: claude-code:claude-sonnet-5-5
---

# scripts/repo/layers.py

## Purpose
Defines the graph-side layers of the repo pipeline and the shared "tail" every layer ends with. `build_layers` folds whatever artifacts exist into the memory report, semantic index, repo context and AI-target injection files, all stamped with a single commit. The `run_*` functions are the commands that end in that tail: graph, reindex, remember, structure and query. The wiki and arch commands in `scripts/repo/commands.py` reuse the same tail.

## Key elements
- `require_pipeline_artifacts(repo_path)`: raises `UserError` unless the execution artifact (`EXECUTION.md` under `config.OUT_DIR`) exists.
- `build_layers(repo_path, target, *, mode, ai_target, head)`:
  - Writes the memory report, builds the index, syncs memory entries, writes the repo context and injects for the AI target.
  - Refreshes the browser start page, prints a build report and returns per-layer records (execution, memory, index, context) for the state file.
  - `head` always comes from the caller and is never resolved inside this function.
- `rebuild_pinned(...)`: rebuilds the tail for layers that don't touch the graph (wiki, arch). It uses `baseline_head`, so the baseline doesn't move, then calls `refresh_state_layers`. `extra_layers` lets the caller add its own record.
- `rebuild_at_head(...)`: rebuilds the tail and calls `write_state`, advancing the baseline to `head`. Only the graph layer does this.
- `run_graph(...)`:
  - Resolves HEAD once, before graphify runs.
  - Then runs `run_graphify`, then `execution_generate`, then `rebuild_at_head`.
  - Mode is `update` or `extract`.
- `run_reindex(...)`: regenerates the execution artifact, then does a pinned rebuild with mode `reindex`.
- `run_remember(...)`: stores one memory entry via `repo_memory.add_entry`, using the existing index revision if there is one. Then does a pinned rebuild with mode `memory-update`.
- `run_structure(...)`:
  - Validates argument counts against `_STRUCTURE_ARITY` and loads the typed graph from `config.GRAPH_JSON`.
  - Dispatches to `graph_query.overview`, `find`, `show` or `path`, and prints the result as JSON.
  - Returns exit code 1 if the answer contains an `"error"` key.
- `STRUCTURE_ACTIONS`: the action names (`overview`, `find`, `show`, `path`), exported for the CLI parser's `choices`.
- `run_query(repo_path, query_text, top_k)`: prints the top semantic matches. Excerpts are cut at 320 characters, and a missing index becomes a `UserError`.

## Relationships
- `scripts/repo/graphify.py`: `run_graphify` is called by `run_graph`.
- `scripts/repo/execution.py`: `generate` produces the execution artifact in `run_graph` and `run_reindex`.
- `scripts/repo/state.py`: `baseline_head`, `refresh_state_layers` and `write_state` control whether the baseline stays pinned or advances.
- `scripts/repo/graph_data.py`: supplies `Graph` and `load_model` for `structure`.
- `scripts/repo/vault.py`: `repo_display_name` is used for the start page.
- `scripts/shared/providers.py`: `LlmTarget` supplies the provider and model recorded in the layer metadata.
- `scripts/shared/utils.py`: `UserError` is raised for user-facing failures.
- `scripts/repo/commands.py`: the wiki and arch commands reuse the shared tail.
- `scripts/repo.py`: the CLI entry point, which is expected to dispatch to the `run_*` functions and use `STRUCTURE_ACTIONS`.
- `tests/test_graph_query.py`: tests the structure query side that `run_structure` exposes.
- Sibling `repo` modules used directly: `git`, `graph_query`, `start_page`, `index`, `injection` and `memory`.

## Notes
- The caller's `head` is stamped on every artifact. This keeps commits consistent even if HEAD moves while the pipeline runs.
- `rebuild_pinned` deliberately avoids resolving a fresh HEAD, so only graphify runs move the graph baseline.
- When no injection files are written, the report says either "neutral target selected" or "all managed blocks already current".
- `run_reindex` regenerates the execution artifact, so fixes to it can be validated without a full graph run.
