---
source: tests/test_repo_cli.py
generated_at: 2026-12-09T00:20:29.204655+00:00
model: claude-code:claude-sonnet-5-5
---

# tests/test_repo_cli.py

## Purpose
Pytest suite for the repo CLI's supporting modules: graph gating (`repo.graphify`), state-file readers and writers (`repo.state`), layer building and reindexing (`repo.layers`), and git-status parsing. It covers the `.2brain/` directory conventions and keeps several pipeline invariants from regressing, such as pinning the graph baseline head and stamping an explicit head.

## Key elements
- `_git_commit(path)`: helper that creates a git repo with one commit and returns the HEAD sha.
- `_write_graph(path, node_count)`: helper that writes `.2brain/graphify-out/graph.json` with the given number of nodes.
- `TestGraphNodeCount`: `graphify.graph_node_count` reads the node count from `graph.json`. It returns 0 if the file is missing or the JSON is invalid.
- `TestGraphReportIsOptional`: `GRAPH_REPORT` is not in `layers._REQUIRED_PIPELINE_ARTIFACTS`, and an `EXECUTION.md` path still is.
- `TestStateLayerRefresh`: `state.refresh_state_layers` updates layer records (e.g. index `chunk_count`) but leaves the pinned `head` unchanged. An empty `head` writes no state file. It uses a `state_repo` fixture that patches `git.in_repo`.
- `TestBaselineHead`: `state.baseline_head` returns the recorded head, or `""` if the state is missing or corrupt.
- `TestArchRate`: `state.arch_rate` returns the recorded `layers.arch.seconds_per_file`. It returns `None` if the state is missing, has no arch layer, or is corrupt.
- `TestBuildLayersHeadIsExplicit`: `layers.build_layers(..., head=...)` stamps the passed head into the generated repo-context output file, not the live git HEAD.
- `TestGraphFreshnessAdviceRewrite`: `graphify.rewrite_graph_freshness_advice` replaces graphify's own advice (`git rev-parse HEAD`, `graphify update .`, `graphify query`) with `2brain check/…/query <repo>` commands. A report without the "Graph Freshness" heading is returned unchanged.
- `TestReindexRegeneratesExecution`: `layers.run_reindex` regenerates the execution-knowledge output from current repo metadata, for example `package.json` scripts producing `npm run test`.
- `test_parse_porcelain_z`: parametrized test of `state.parse_porcelain_z`. Rename and copy entries keep the new path, the trailing old-path field is skipped, and paths with spaces are handled.

## Relationships
- Imports `git`, `graphify`, `layers` and `state` (as `repo_state`) from the `repo` package, which is part of the `scripts/repo.py` CLI area. It tests those modules directly and does not run the CLI itself.
- Imports `LlmTarget` from `scripts/shared/providers.py`. It builds `LlmTarget("ollama", "qwen3:8b")` to pass into `build_layers` and `run_reindex`.

## Notes
- Tests use `tmp_path` and write under `.2brain/`, with state in `.2brain/.2brain-state.json`.
- Test docstrings reference design items (C1, C4, A1): callers read the baseline head once and pass it to both `build_layers` (stamping) and `refresh_state_layers` (pinning).
- The graph baseline must only advance when graphify runs. If it advanced earlier, `--check` would report a stale graph as fresh.
- Tests that call `_git_commit` or `run_reindex` need a working `git` binary.
