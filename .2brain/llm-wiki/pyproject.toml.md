---
source: pyproject.toml
source_sha256: efc55e83431e1fb52fa57a113d971bd72b431a61b59e1e76f06ffd1c4a56c929
context_sha256: 1db6f1e92515af6467e76d17917651897685b578d8c480dda6db78731674b2a0
generated_at: 2026-12-09T00:04:28.359785+00:00
model: claude-code:claude-sonnet-5-5
---

# pyproject.toml

## Purpose
Project manifest for `knowledge-hub` (v0.2.0), a "second-brain stack" covering vault ingestion (`2brain -q`) and repo graph/wiki generation (`2brain`). It declares runtime dependencies, a host-side `dev` extra, and the configuration for pytest and ruff. It requires Python >=3.12.

## Key elements
- **`[project]`**: name, version, `requires-python = ">=3.12"`, and runtime dependencies: `requests`, `python-dotenv`, `anthropic`, `openai`, `faster-whisper`, `pypdf`, `beautifulsoup4`, `pathspec`, and `graphifyy==0.9.13` (pinned).
- **`[project.optional-dependencies] dev`**: `pytest`, `ruff==0.17.3`, plus `pathspec` and `python-dotenv`. These are the only runtime packages the pure-logic tests import.
- **`[tool.pytest.ini_options]`**: `pythonpath = ["scripts", "patches/codeboarding"]` and `testpaths = ["tests"]`.
- **`[tool.ruff]`**: line length 120, target `py312`, `src = ["scripts", "tests"]`.
- **`[tool.ruff.lint]`**: selects `E, F, I, UP, B, SIM, C90, PLR0912, PLR0913, PLR0915, PLR1702`. It turns on `preview` with `explicit-preview-rules`, so only the named rules are enabled. It ignores `E501` and `SIM108`.
- **`[tool.ruff.lint.mccabe]`**: `max-complexity = 10`.
- **`[tool.ruff.lint.pylint]`**: `max-branches = 12`, `max-args = 7`, `max-statements = 50`, `max-nested-blocks = 3`.

## Relationships
This file has no graph neighbors. It is standalone configuration read by the tooling (pip, pytest, ruff), and no other file in the dependency graph imports it or is imported by it.

## Notes
- `graphifyy` is pinned to `0.9.13` on purpose. The comment says it ships near-daily and has made breaking CLI changes between releases, such as `extract` no longer writing its report file. Bump it deliberately.
- The `dev` extra is not installed into the container image. It leaves out the LLM SDKs and `faster-whisper`, because nothing under `tests/` touches a provider, so the host dev venv installs quickly.
- The pytest `pythonpath` mirrors how the container runs scripts, so tests and production use the same import layout (for example `from repo import wiki`).
- `PLR1702` is a preview rule in ruff. Enabling `preview` here doesn't turn on other preview rules.
- `E501` is ignored because long explanatory comments are intentional. `SIM108` is ignored to keep if/else blocks easier to scan than ternaries.
- The `ruff` version is pinned to `0.17.3`.
