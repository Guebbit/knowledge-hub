---
source: scripts/repo/arch.py
source_sha256: e52ba78d33c2c2fa5e7d42cf39e09fb63b1a3b35367cf149ae580dae45b0485c
context_sha256: 09f45d0377f57d61807717ea723ba1a17162d0ca922d5b7fe458516af78d5f3f
generated_at: 2026-12-09T00:06:56.192240+00:00
model: claude-code:claude-sonnet-5-5
---

# scripts/repo/arch.py

## Purpose
Generates the "architecture layer" for 2brain: narrative component pages and Mermaid diagrams describing a repo's main subsystems and how they interact. It sits above the per-file wiki (`scripts/repo/llm_wiki.py`). It wraps CodeBoarding (MIT-licensed static analysis plus LLM reasoning). It is opt-in and expensive, run via `2brain arch <repo>` and never by `2brain graph`. Pages are mirrored into `<OUT_DIR>/arch/`, where the semantic index folds them in and they surface through `2brain query` and the repo context file.

## Key elements
- **Swap seam**: everything CodeBoarding-specific is meant to live in `_run_codeboarding()` (how the tool is invoked) and `_codeboarding_dir()` (where it writes its output). Replacing the generator means reimplementing those two. `_run_codeboarding()` is referenced in the docstring but falls outside the visible part of the file.
- `arch_dir(repo_path)`: the canonical, indexed output directory (`<repo>/<config.ARCH_DIR>`).
- `_codeboarding_dir(repo_path)`: CodeBoarding's native working/baseline directory, `<repo>/.codeboarding`.
- `_has_baseline(repo_path)`: true only if both `analysis.json` and `fingerprint.json` exist.
- `_RENDER_SCRIPT`: inline Python run in CodeBoarding's own venv. It calls `output_generators.rendering.render_docs(...)` to render Markdown from `analysis.json`, because `--local` analysis writes only `analysis.json`.
- `_PROVIDER_ENV_KEYS`: the full list of provider credential and selection env vars. They are scrubbed from the child environment so that exactly one provider is visible.
- `_provider_credentials(provider)`: maps `ollama`, `openai` and `anthropic` to the env vars CodeBoarding needs. It raises an actionable `ValueError` for `claude-code` and for unknown providers.
- `_require_key(var, provider)`: reads an env var or raises a `ValueError` that points the user to `.env` or `--preset fast`.
- `_timeout_env()`: when `REPO_ARCH_AGENT_TIMEOUT` is set, sets `CODEBOARDING_AGENT_TIMEOUT_FIRST` and `CODEBOARDING_AGENT_TIMEOUT_RETRY` to it.
- `_window_env(provider)`: sets `CODEBOARDING_CONTEXT_WINDOW` and `CODEBOARDING_READ_FILE_LINES` so the patched agent budgets against the real context window. It relies on `_context_window` and `_read_chunk_lines`, which aren't visible in the shown portion.
- `_provider_env(provider, model)`: builds the child-process env exposing only the selected provider's credentials. The rest of it is outside the visible portion.
- `_count_candidate_files`, `_estimated_seconds`, `_print_estimate`: estimate runtime as in-scope file count × a prior recorded rate. The fallback is `_DEFAULT_SECONDS_PER_FILE = 7.0`.

## Relationships
- `scripts/repo/commands.py`: the code comments say `run_arch` there records the real seconds-per-file rate that feeds `prior_rate` here.
- `scripts/repo.py`: the docstring says it holds the CLI wiring for `arch`.
- `scripts/repo/vault.py`: imports `mirror_layer`, `prune_markdown` and `repo_display_name`. They mirror and prune the pages in `<OUT_DIR>/arch/`.
- `scripts/shared/progress.py`: provides `format_duration`, used in the estimate output.
- `scripts/shared/providers.py`: provides `LlmTarget`, imported by this file.

## Notes
- `analysis.json` alone is not a valid baseline. CodeBoarding overwrites it at intermediate checkpoints, so a killed run leaves a partial file. Without `fingerprint.json`, CodeBoarding would silently produce degraded output in incremental mode, so a missing fingerprint forces a full re-analysis.
- The `render_docs` import path changed between CodeBoarding versions (`codeboarding_workflows.rendering` through 0.13.8, `output_generators.rendering` from 0.13.10). CodeBoarding is pinned in `Dockerfile.scripts`, so re-check the import when bumping the version.
- Provider selection in CodeBoarding depends on which credential is present, so all known keys are stripped before one provider's are set.
- `claude-code` is rejected because CodeBoarding has no CLI or subscription backend.
- The agent timeout and context-window env vars depend on build-time patches (`Dockerfile.scripts`, `patches/codeboarding/context_budget.py`).
- `config.OLLAMA_URL` is already stripped of `/v1`, which is the form CodeBoarding wants.
- The file count is only a proxy. CodeBoarding does its own analysis, and the recorded rate corrects the estimate on later runs.
- `.codeboarding/` is marked generated in `scripts/shared/config.py`. This file does not rewrite the staleness baseline, which only graphify moves.
