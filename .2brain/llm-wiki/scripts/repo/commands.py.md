---
source: scripts/repo/commands.py
source_sha256: baf0dad225d738b254cdda56b619e960d087da599e54af71955cdebfbc1feb21
context_sha256: d621e989be65a10b5e8af20d083c46f02abb90760a4e63a4a8d8b903c2ffcfb2
generated_at: 2026-12-09T00:07:17.516572+00:00
model: claude-code:claude-sonnet-5-5
---

# scripts/repo/commands.py

## Purpose
Implements the layer commands that call an LLM: `wiki`, `arch`, and `all` (graph → wiki → arch → map). Each command resolves what to do, runs its generator, folds the result into the shared tail in `scripts/repo/layers.py`, optionally mirrors into the vault, then reports. Failures are raised as `UserError`. Only the CLI entry point turns that into an exit.

## Key elements
- `LayerTargets` — frozen dataclass holding the `LlmTarget` for each of the `graph`, `wiki` and `arch` layers of an `all` run.
- `run_wiki(repo_path, target, options, *, scope, target_files=None)` — generates the per-file wiki (optionally limited to explicit files), then the module tier. Unless `plan_only`, it calls `rebuild_pinned(mode="wiki")`, mirrors to the vault if enabled, and reports.
- `run_arch(repo_path, target, options)` — generates the architecture layer. Unless `plan_only`, it calls `rebuild_pinned(mode="arch")`, passing a timing record as `extra_layers`, mirrors to the vault if enabled, and reports.
- `run_all(repo_path, targets, options, *, scope, build_map)` — runs graph → wiki → arch → map, then `offer_hook` and `print_summary`. Returns exit code 0, or 1 if the map step failed.
- `_layer_errors` — context manager that re-raises the listed exception types as `UserError`.
- `_normalize_target_files` / `_resolve_only` — resolve explicit wiki targets to repo-relative POSIX paths. They fail with `UserError` if a path is outside the repo or not a file.
- `_run_module_tier` — builds module notes from the per-file pages via `repo_modules.generate`. It returns `None` when there are no candidates.
- `_mirror_to_vault`, `_mirror_wiki` — mirror a layer into `config.VAULT_PATH`. `_mirror_wiki` mirrors only the module tier, after pruning the legacy flat per-file mirror.
- `_arch_timing_record` — builds the `"arch"` state record (file count, elapsed seconds, seconds per file, timestamp). It returns `{}` if nothing was measured.
- `_run_map_step`, `_map_status`, `_announce_layer`, `_report_wiki` — helpers for the map step, the summary rows, and progress output.

## Relationships
- **Generators:** `scripts/repo/llm_wiki.py` (`generate`, `read_pages`, `prune_legacy_vault_mirror`, `WikiSummary`), `scripts/repo/modules.py` (`generate`, `select_modules`, `mirror_to_vault`), and `scripts/repo/arch.py` (`generate`, `mirror_to_vault`, `ArchSummary`).
- **`scripts/repo/layers.py`:** provides `run_graph` (the graph step of `all`) and `rebuild_pinned` (the shared tail after wiki and arch).
- **`scripts/repo/graphify.py`:** `graph_baseline_exists` decides whether the graph step runs incrementally.
- **`scripts/repo/map_command.py`:** `run_map` is the last step of `all`.
- **`scripts/repo/options.py`:** `RunOptions` supplies `force_all`, `plan_only`, `mirror_vault`, `mirror_explicit` and `ai_target`.
- **`scripts/repo/scope.py`:** `Scope` is passed into the wiki run and recorded in the summary.
- **`scripts/repo/state.py`:** `arch_rate` gives the prior seconds-per-file rate for arch.
- **`scripts/repo/summary.py`:** `record` and `print_summary` build the final report.
- **`scripts/repo/vault.py`:** `repo_display_name` titles the summary.
- **`scripts/repo/hook.py`:** `offer_hook` runs at the end of `all`.
- **`scripts/shared/providers.py`:** `LlmTarget`.
- **`scripts/repo.py`:** the CLI entry point that turns `UserError` into an exit.
- **`docs/graph-map.md`:** listed as a graph neighbor. This file does not interact with it directly.

## Notes
- A map failure in `run_all` does not raise. `_run_map_step` returns the error string, and `run_all` prints a warning and returns 1. All earlier layers are already written, and the warning suggests retrying with `2brain map <repo>`.
- `--no-map` skips the map and records "skipped (--no-map)".
- `run_all` resolves the AI target once in the caller and reuses it, so a full run never prompts more than once.
- When mirroring is auto-enabled, a layer with nothing to mirror only prints a warning. Only an explicit `--mirror-vault` (`mirror_explicit`) makes it an error.
- `plan_only` returns early from `run_wiki` and `run_arch`, skipping index and context rebuild, mirroring and reporting.
- The module tier runs on every wiki run so its links stay in step with the file set. The wiki's `rebuild_pinned` uses the module target when modules were produced.
- `run_arch` also converts `RuntimeError` into `UserError`. `run_wiki` converts only `FileNotFoundError` and `ValueError`.
- `incremental` in `run_all` is true only when `force_all` is off and a graph baseline exists.
