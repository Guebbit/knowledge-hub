---
generated_at: 2026-12-09T00:21:53.647723+00:00
model: claude-code:claude-sonnet-5-5
---

# Repository Overview

This repository is a Python CLI toolkit, driven mainly through a command called `2brain`. From the file names and docs, it builds a navigable "brain" or knowledge vault for a code repository. It combines a code graph, architecture maps, and LLM-generated wiki pages. It can use local models through Ollama or GitHub Copilot as the provider. The details below come only from file and doc names, and some may be imprecise.

## Main areas

- **Entry points and wrappers**
  - `scripts/2brain.sh` and `scripts/2brain.ps1` are shell wrappers for Linux/macOS and Windows.
  - `scripts/main.py` is the Python entry point.
  - `scripts/repo.py` is the central hub, connected to 45 files in the dependency graph.
  - `docker-compose.yml` and `docker-compose.windows.yml` provide containerized runs.
  - `scripts/ollama.sh` is a helper for Ollama.
- **`scripts/repo/`: the core repo-analysis package**
  - Commands and options: `commands.py`, `options.py`, `presets.py`, `execution.py`, `map_command.py`, `hook.py`.
  - Graph handling: `graph_data.py`, `graph_labels.py`, `graph_map.py`, `graph_query.py`, `graphify.py`.
  - Architecture and layout: `arch.py`, `layers.py`, `modules.py`, `floorplan.py`, `scope.py`.
  - Output and rendering: `llm_wiki.py`, `vault.py`, `html_view.py`, `start_page.py`, `mermaid_asset.py`, `summary.py`, `index.py`.
  - State and validation: `state.py`, `memory.py`, `validate.py`, `git.py`, `injection.py`.
- **`scripts/brain/`**: `builder.py` and `readers.py`, which build and read the generated "brain".
- **`scripts/shared/`**: shared utilities used across the scripts.
  - `utils.py` (27 connections) and `providers.py` (22) are the most connected.
  - Also `cli.py`, `config.py`, `model_size.py`, `progress.py`.
- **`scripts/models.py`**: model handling.
- **`patches/`**: `apply.py` scripts for `codeboarding` and `graphify`, plus `context_budget.py` and `unique_names.py` for `codeboarding`. They appear to patch those third-party tools.
- **`docs/`**: user and internals documentation.

## Where to start reading

1. `README.md` for the overview. It is among the most connected files.
2. `docs/2brain-quick.md` for quick usage, then `docs/2brain.md`.
3. `docs/2brain-why.md` for motivation, and `docs/tour.md` for a walkthrough.
4. `docs/2brain-internals.md` and `CLAUDE.md` for architecture and contributor guidance.
5. `scripts/main.py`, then `scripts/repo.py` and `scripts/repo/commands.py`, to follow the code.

Topic docs:
- `docs/presets.md`
- `docs/ollama.md`
- `docs/copilot-only.md`
- `docs/graph-map.md`
- `docs/after-use.md`

`PLAN.md` holds planning notes, and `pyproject.toml` has the project configuration.
