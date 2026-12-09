---
source: tests/test_arch.py
generated_at: 2026-12-09T00:15:20.341142+00:00
model: claude-code:claude-sonnet-5-5
---

# tests/test_arch.py

## Purpose
Unit tests for the architecture layer (`arch`, imported from `repo`), which drives CodeBoarding. They cover baseline detection for incremental runs, context-window env configuration, duration estimates, step parsing of CodeBoarding logs, detection of "requires full analysis" output, and plan-mode provider validation.

## Key elements
- `_codeboarding_dir(repo)`: helper that creates and returns `<repo>/.codeboarding`.
- `TestHasBaseline`: `_has_baseline` is true only when both `analysis.json` and `fingerprint.json` exist. A lone `analysis.json` is not a baseline, because a run killed mid-pipeline leaves one behind. A lone `fingerprint.json` is not a baseline either.
- `TestContextWindow`: checks `_provider_env` and `_read_chunk_lines`.
  - The ollama preset uses the configured `OLLAMA_NUM_CTX` for `CODEBOARDING_CONTEXT_WINDOW` and also sets `CODEBOARDING_READ_FILE_LINES`.
  - `REPO_ARCH_CONTEXT_TOKENS` overrides the window for any provider. `0` disables the budget, and a non-numeric value raises `ValueError`.
  - A cloud preset with no override gets no budget variables.
  - `_read_chunk_lines` scales with the window. It has a floor of 60 and a cap of 300, and it returns 121 at 32768 and 242 at 65536.
- `TestEstimatedDuration`: `_estimated_seconds(files, rate)` is files × rate. With no prior rate it uses `_DEFAULT_SECONDS_PER_FILE`. `_print_estimate` prints "last recorded rate" or "conservative default" depending on the source.
- `_REAL_STEP_LOG_LINE` and `TestParseStep`: `_parse_step` pulls the `step=` name out of a real "Token Usage" log line. It returns `None` for unrelated or empty lines.
- `TestRequiresFullAnalysis`: `_requires_full_analysis` finds `"requiresFullAnalysis": true` in pretty-printed JSON mixed into other output. It returns false when the flag is absent or false.
- `TestPlanRejectsUnsupportedProviders`: `arch.generate(..., plan_only=True)` raises `ValueError` matching "claude-code" for `LlmTarget("claude-code", ...)`.

## Relationships
- Imports `arch` from `repo` (the `scripts/repo.py` side of the graph), and every test exercises its private helpers and `generate`.
- Imports `LlmTarget` from `shared.providers` (`scripts/shared/providers.py`) in the plan-mode test.
- Uses a `repo` fixture that is not defined in this file. It is presumably supplied by a conftest.

## Notes
- The tests rely on `monkeypatch` to set or clear `REPO_ARCH_CONTEXT_TOKENS`, `OPENAI_API_KEY` and `OLLAMA_NUM_CTX`.
- Docstrings refer to `patches/codeboarding/context_budget.py` and to a comment above `_FINGERPRINT_FILENAME` in `arch.py`.
- The log-line test uses a real log sample so the parser stays tied to CodeBoarding's actual format.
