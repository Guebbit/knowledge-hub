---
source: tests/test_all_map_step.py
source_sha256: d3c5af842bb11e76ecec26359d2eb3e68550a8abb989fe212c18ea7ccc3b73d5
context_sha256: d9d321d18100f74c4f34a18b4e00fcf949e106b472c334c652d237597c2aa5e3
generated_at: 2026-12-09T00:15:06.330922+00:00
model: claude-code:claude-sonnet-5-5
---

# tests/test_all_map_step.py

## Purpose
Tests that the `all` command (`commands.run_all`) runs the map as its final step, and that a map failure doesn't discard the other layers' work. A failed map still prints the summary and only changes the exit code to non-zero.

## Key elements
- `_TARGET` / `_OPTIONS`: a shared `LlmTarget("ollama", "m")` and a plain `RunOptions` (`ai_target="none"`, no force, no plan-only, no mirroring). The replaced layers never read them.
- `steps` fixture: uses `monkeypatch` to replace the `commands` functions with recorders. It stubs `graph_baseline_exists` (returns `False`), `run_graph`, `run_wiki`, `run_arch`, `run_map` and `print_summary`, and no-ops `offer_hook` and `repo_display_name`. It returns the ordered list of steps that ran.
- `_run_all(build_map=...)`: calls `commands.run_all("/repo", LayerTargets(graph, wiki, arch), _OPTIONS, scope=None, build_map=...)`.
- `test_map_runs_after_the_three_layers`: with `build_map=True`, exit code is 0 and the order is graph, wiki, arch, map, summary.
- `test_no_map_skips_only_the_map`: with `build_map=False`, exit code is 0 and the steps are graph, wiki, arch, summary.
- `test_map_failure_still_prints_the_summary_and_exits_non_zero`: `run_map` raises `UserError("node is not installed")`. The exit code is 1, the summary still runs, and stdout contains `map step failed: node is not installed`.
- `test_summary_row_says_what_happened_to_the_map`: a parametrized check of `commands._map_status(build_map, error)`. It expects "skipped" when the map is off, "FAILED" when there is an error, and "index.html" on success.

## Relationships
- `scripts/repo.py`: the `commands` module that the tests patch and call (`run_all`, `LayerTargets`, `_map_status`, and the layer functions). This file imports it as `from repo import commands`.
- `scripts/repo/options.py`: provides `RunOptions`, used to build `_OPTIONS`.
- `scripts/shared/providers.py`: provides `LlmTarget`, used to build `_TARGET`.
- `scripts/shared/utils.py`: provides `UserError`, which the failing map step raises.
- `tests_test_all_map_step_py_monkeypatch`: the pytest `monkeypatch` usage in the `steps` fixture and the failure test.

## Notes
- No real layers run. Everything `run_all` calls is replaced, so these tests cover orchestration, ordering and exit codes only.
- `test_summary_row_says_what_happened_to_the_map` calls the private helper `_map_status` directly.
