---
source: scripts/repo.py
source_sha256: 2c10336ae48d07e1f9476c560474d0564d88b9b25a83729e0b1f7f1ff38e730e
context_sha256: 8b2e0b214e3655a063347c403bf827c0376ec01917d01be0bc3f75ea7c01f877
generated_at: 2026-12-09T00:06:35.038238+00:00
model: claude-code:claude-sonnet-5-5
---

# scripts/repo.py

## Purpose
The `2brain` CLI entry point: a repository-intelligence pipeline that builds graph, wiki, architecture and visual-map layers for any codebase. It defines the argparse subcommands, resolves presets, credentials and run options, and dispatches each subcommand to a layer implementation under `scripts/repo/`. A bare `2brain <repo>` defaults to the `all` subcommand.

## Key elements
- **`_HANDLERS`**: maps subcommand names to handlers. The names are `all`, `graph`, `check`, `hook`, `reindex`, `query`, `structure`, `map`, `remember`, `wiki` and `arch`. Each handler takes the parsed `argparse.Namespace` and returns an exit code. A comment says the parser must define exactly these names.
- **`_cmd_all`**:
  - Resolves `RunOptions` and the repo scope (`repo_scope.resolve`).
  - Builds a `LayerTargets` with separate graph, wiki and arch presets. Each distinct target is preflighted once via `settle`, so a shared missing key is asked for only once.
  - Calls `run_all`, passing `build_map=not args.no_map`.
- **`_cmd_graph` / `_cmd_reindex` / `_cmd_remember`**: resolve the preset target and AI target, announce them, then call `run_graph`, `run_reindex` or `run_remember`.
- **`_cmd_wiki`**:
  - Rejects explicit FILE targets combined with `--force-all`.
  - Resolves scope, which is not interactive for `--plan`.
  - Calls `run_wiki`, then `print_summary`.
- **`_cmd_arch`**: calls `run_arch`, then `print_summary`.
- **`_cmd_check`, `_cmd_hook`, `_cmd_query`, `_cmd_structure`, `_cmd_map`**: thin wrappers around `check`, `install_hook`, `run_query`, `run_structure` and `run_map`.
- **`_run_options`**: builds `RunOptions` from the flags. Plan runs use the `neutral` AI target and skip the AI-target prompt.
- **`_target_for`**: resolves a layer's `LlmTarget` from `--preset` or the env keys, then runs `preflight_credentials`.
- **`_announce_target` / `_announce_run`**: print the provider, model, AI target and vault lines.
- **`_with_default_command`**: prepends `all` to argv when no known subcommand is given. It leaves `-h`/`--help` alone.
- **`_add_repo_argument` / `_add_ai_target` / `_add_preset`**: shared parser helpers. The repo argument defaults to `/target-repo`.
- **Shared help strings**: `_AI_TARGET_HELP`, `_INCLUDE_HELP`, `_EXCLUDE_HELP` and `_RESCOPE_HELP`.

## Relationships
- **`scripts/repo/commands.py`**: supplies `LayerTargets`, `run_all`, `run_arch` and `run_wiki`.
- **`scripts/repo/layers.py`**: supplies `run_graph`, `run_query`, `run_reindex`, `run_remember`, `run_structure` and `STRUCTURE_ACTIONS`.
- **`scripts/repo/map_command.py`**: supplies `run_map`.
- **`scripts/repo/hook.py`**: supplies `install_hook`.
- **`scripts/repo/state.py`**: supplies `check`.
- **`scripts/repo/options.py`**: supplies `RunOptions`, `resolve_ai_target` and `resolve_mirror_vault`.
- **`scripts/repo/presets.py`**: supplies the `*_PRESET_KEYS` constants and `resolve_preset`.
- **`scripts/repo/injection.py`**: supplies `AI_TARGETS` for the `--ai-target` choices.
- **`scripts/repo/summary.py`**: supplies `print_summary`.
- **Other neighbors**: `scripts/repo/arch.py`, `scripts/repo/execution.py`, `scripts/repo/floorplan.py`, `scripts/repo/index.py` and `scripts/repo/start_page.py` are not imported here directly. They are presumably reached through the layer and command modules. `docs/graph-map.md` is listed as a neighbor and documents the graph.

## Notes
- The module docstring is the usage reference. It describes `.2brainignore` scope persistence, which is asked once on the first run and is hand-editable afterwards. It also describes vault mirroring into `vault/Projects/<repo-name>/Generated/`, which `--no-mirror-vault` or `REPO_MIRROR_VAULT=0` turns off.
- Per the docstring, a bare run's graph step is incremental when graphify output already exists. `--force-all` rebuilds every layer.
- `--plan` runs make no LLM calls and skip the AI-target prompt.
- This view of the file is truncated, so the parser construction and the `main` function are not covered here.
