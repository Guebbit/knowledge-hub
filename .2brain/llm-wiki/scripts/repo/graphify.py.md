---
source: scripts/repo/graphify.py
source_sha256: 9072419748b414b1bc81417499d6a95e4abe667f40132746fdbb8f1071db9c7f
context_sha256: 49987b88418e688502804e1c77df06c50e3f30c98c218e09793fe67b3aa10782
generated_at: 2026-12-09T00:09:04.831340+00:00
model: claude-code:claude-sonnet-5-5
---

# scripts/repo/graphify.py

## Purpose
Wraps the pinned third-party `graphify` graph extractor. It runs graphify as a subprocess, then tidies its output. All graphify-specific behavior is kept in this module: command lines, env vars, and the advice text it renders. graphify ships often and has made breaking CLI changes, so this isolates the exposure.

## Key elements
- `BACKEND_MAP`: maps this project's provider names to graphify backends. `anthropic` maps to `claude`, `openai` to `openai`, `ollama` to the custom `ollama-json`, and `claude-code` to `claude-cli`.
- `run_graphify(repo_path, provider, model, update)`: the main entry point.
  - It raises `UserError` for an unsupported provider.
  - It runs either `graphify update .` or `extract` followed by `cluster-only`.
  - It raises `UserError` on a non-zero exit.
  - It then stamps community names and neutralizes the advice text.
- `run_with_heartbeat(...)`: runs a command with inherited stdio. A daemon thread prints "still running (Ns elapsed)" every 20 seconds, so long local-inference runs don't look hung.
- `_graphify_env(provider, model)`: builds the subprocess environment.
  - It always sets `GRAPHIFY_OUT` to `config.GRAPHIFY_OUT`.
  - For `claude-code` it sets `GRAPHIFY_CLAUDE_CLI_MODEL`.
  - For `ollama` it sets `GRAPHIFY_OLLAMA_MODEL`.
- `_extract_command(...)`: builds the `graphify extract` command line. For Ollama it adds `--max-concurrency 1` and a `--token-budget` of `OLLAMA_NUM_CTX` minus 18384 reserved tokens, with a floor of 4096.
- `_run_cluster_only(...)`: runs `graphify cluster-only` to name communities and write the graph report. It is skipped when the graph has fewer than `_GRAPH_CLUSTER_MIN_NODES` nodes.
- `graph_node_count(repo_path)`: reads the `nodes` list length from graphify's graph output. It returns 0 if the file is missing or unreadable.
- `graph_baseline_exists(repo_path)`: true if both the graph and manifest output files exist, meaning an incremental `update` is possible.
- `_stamp_names(repo_path)`: calls `stamp_community_names` and prints the outcome. A skipped step is reported, never fatal.
- `rewrite_graph_freshness_advice(text, repo_path)`: a pure function. It replaces graphify's "run `graphify update .`", "`git rev-parse HEAD`" and "`graphify query`" advice with `2brain` commands.
- `neutralize_graphify_advice(repo_path)`: applies that rewrite to graphify's report in place. It warns if the `## Graph Freshness` heading is absent.

## Relationships
- `scripts/repo/graph_labels.py`: provides `stamp_community_names`, `StampOutcome` and `LABELS_FILENAME`. They are used to copy community names into the graph output after each graphify call.
- `scripts/shared/utils.py`: provides `UserError`, raised on unsupported providers and non-zero graphify exits.
- `scripts/repo/commands.py` and `scripts/repo/layers.py`: neighbors in the dependency graph. This file doesn't import them, so any interaction is on their side, such as calling `run_graphify` or the helpers.

## Notes
- Every graphify invocation must carry `GRAPHIFY_OUT`, including `update` and `cluster-only`. Otherwise output splits between the managed tree and graphify's default at the repo root.
- With the `claude-code` provider, graphify's `claude-cli` backend ignores `--model`. The model is passed via env var instead.
- `extract` no longer clusters or writes the graph report as of graphifyy 0.9.x, hence the separate `cluster-only` step. `update` still does this inline.
- The cluster threshold is read from the `REPO_GRAPH_CLUSTER_MIN_NODES` env var and defaults to 500.
- Advice rewriting works on the rendered text, not on graphify itself. A graphify version bump therefore can't break it, but unmatched text is silently left unchanged.
