---
tags:
  - 2brain
  - 2brain/module
  - project/knowledge-hub
type: module
module: scripts/shared/
files: 6
updated: 2026-12-09T00:22:41.821874+00:00
---

# scripts/shared/

## Purpose

`scripts/shared/` holds the cross-cutting code that the rest of the 2brain scripts build on: configuration, LLM provider access, progress reporting, interactive CLI helpers, and a few small utilities. It keeps these in one place so the other layers don't each carry their own copy.

## Key parts

- **Configuration** (`config.py`): the central settings module. Every setting comes from environment variables. These are loaded from `.env` through `python-dotenv` when it is installed (host runs), or injected by `docker-compose.yml` inside Docker. It also holds the path and naming constants that define what 2brain generates inside a target repository.
- **LLM access** (`providers.py`): provider adapters behind one public entry point, `call_llm()`. The caller names the provider and model. The module falls back to a local model when a cloud credential is missing. It reads and writes no module-level state, so different layers can use different models in the same process.
- **Model checks** (`model_size.py`): warns when a local LLM looks too small to trust. Small models invent symbols and relationships more often, and the validator can only send a page back once. Size is read from the model name alone (e.g. `qwen3:8b`, `llama3.1:70b`).
- **User interaction and feedback** (`cli.py`, `progress.py`):
  - `cli.py` holds everything that calls `input()` or checks `isatty()`. This keeps the library modules free of both, so they are safe to call from tests, pipes and CI.
  - `progress.py` reports per-step progress for the long LLM-backed runs (wiki and module). It shows a counter, elapsed time and an ETA, so users can tell a working run from a hung one. It covers calls the project makes itself. Graphify gets a heartbeat in `repo.py` instead.
- **Small helpers** (`utils.py`): an error type for user-facing failures, a CLI exit helper, a UTC timestamp function, and a filename slugifier.

## How it connects

The dependency graph links this module to `scripts/`, `scripts/brain/`, `scripts/repo/` and `tests/`. The layers under `scripts/` are its consumers. The wiki and module runs are the long LLM-backed work that `providers.py` and `progress.py` serve. `tests/` is also linked, and `cli.py`'s design keeps the library code easy to exercise there. The files provided don't show which specific functions each connected module imports, so this page doesn't claim more than the links themselves.

## Where to start

- `config.py`: it defines the settings and the path and naming constants that most other code depends on.
- `providers.py`: `call_llm()` is the single door to every model, so reading it shows how the LLM-backed layers work.

## Connected modules
```mermaid
flowchart LR
    m_scripts_shared["scripts/shared/"]
    m_scripts["scripts/<br/>6 files"]
    m_scripts_brain["scripts/brain/<br/>2 files"]
    m_scripts_repo["scripts/repo/<br/>28 files"]
    m_tests["tests/<br/>31 files"]
    m_scripts_shared --- m_scripts
    m_scripts_shared --- m_scripts_brain
    m_scripts_shared --- m_scripts_repo
    m_scripts_shared --- m_tests
    style m_scripts_shared stroke-width:3px
```

[[knowledge-hub_scripts|scripts/]] · [[knowledge-hub_scripts_brain|scripts/brain/]] · [[knowledge-hub_scripts_repo|scripts/repo/]] · [[knowledge-hub_tests|tests/]]

## Files
- `scripts/shared/cli.py` — Holds the interactive pieces of the CLI entry points: anything that calls `input()` or checks `isatty()`. Keeping them here leaves the library modules free of both, so they stay safe to call from tests, pipes and CI.
- `scripts/shared/config.py` — Central configuration module. Every setting comes from environment variables, loaded from `.env` via `python-dotenv` when it is installed (host runs) and injected by `docker-compose.yml` inside Docker. It also holds the path and naming constants that define what 2brain generates inside a target repository.
- `scripts/shared/model_size.py` — Warns when a local LLM is too small for the wiki output to be trusted. Small models invent symbols and relationships more often, and the validator can only send a page back once, so an early warning is cheaper than a wiki full of flagged pages. Size is read from the model name only (e.g. `qwen3:8b`, `llama3.1:70b`).
- `scripts/shared/progress.py` — Progress reporting for the long, LLM-backed layers (wiki and module runs). Those runs are sequences of model calls that each take seconds to minutes, so a per-step counter with elapsed time and an ETA lets users tell a working run from a hung one. It covers calls the project makes itself, where the total and the duration of finished steps are known. The docstring contrasts this with graphify, which gets a heartbeat in `repo.py`.
- `scripts/shared/providers.py` — LLM provider adapters. It gives the rest of the codebase one public entry point, `call_llm()`, which sends a prompt to whichever provider and model a caller names. It also handles falling back to a local model when a cloud credential is missing. No module-level state is read or written, so different layers can run on different models in the same process.
- `scripts/shared/utils.py` — Tiny shared helpers used across all modules, kept in one place so there is a single copy to change. It provides an error type for user-facing failures, a CLI exit helper, a UTC timestamp function, and a filename slugifier.

---
[[knowledge-hub_INDEX|← knowledge-hub index]]
