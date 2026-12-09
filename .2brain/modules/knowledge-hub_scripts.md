---
tags:
  - 2brain
  - 2brain/module
  - project/knowledge-hub
type: module
module: scripts/
files: 6
updated: 2026-12-09T00:22:19.298992+00:00
---

# scripts/

## Purpose

`scripts/` holds the entry points for the `2brain` CLI, the "second-brain" tool of the knowledge-hub repo, plus a few host-side management utilities. `2brain` has two modes. **Note mode** uses an LLM to create structured Obsidian notes. **Repo mode** builds repository-intelligence layers (graph, wiki, architecture and a visual map) for any codebase. The files here mostly parse arguments and choose where to run. The heavy logic lives in the sibling packages `brain/`, `shared/` and `repo/`.

## Key parts

- **CLI launchers**
  - `2brain.sh` is the Bash entry point, meant to be aliased globally. It picks whether to run in a container or on the host.
  - `2brain.ps1` is the Windows/PowerShell equivalent. It targets the Windows compose file (CPU/cloud, no GPU) and runs inside the `scripts` compose container.
  - Both are preset-driven through `.env` (`PRESET_*` / `REPO_PRESET_*`), and `--preset NAME` overrides it.
- **Python entry points**
  - `main.py` is note mode. It parses arguments, resolves the LLM target (provider and model), and dispatches to one invocation mode. The modes are generate from a topic, digest a file, explore or split into subtopics, rework, merge, and add `[[wikilinks]]`. It then writes the notes to the vault.
  - `repo.py` is repo mode. It defines the argparse subcommands (graph, wiki, arch, map, query and others). It resolves presets, credentials and run options, then dispatches each subcommand to a layer under `scripts/repo/`. A bare `2brain <repo>` defaults to `all`.
- **Infrastructure helpers**
  - `models.py` is a CLI that downloads, lists and deletes Whisper models (via `faster-whisper`). It currently supports only Whisper. Models live under `MODELS_PATH/whisper/`, bind-mounted from `./models`.
  - `ollama.sh` manages an Ollama server running in a container (Docker, or whatever `CONTAINER_ENGINE` names). It installs a host `ollama` command that forwards into the container, updates the image, repairs NVIDIA GPU access, and reports status. It never deletes models.

## How it connects

- `main.py` delegates its note-generation logic to `scripts/brain/` and `scripts/shared/`.
- `repo.py` dispatches each subcommand to implementations in `scripts/repo/`.
- The launchers (`2brain.sh`, `2brain.ps1`) run these Python files either in the `scripts` compose container or on the host. They rely on compose files and `.env` settings at the repository root. The `.env` file supplies the presets, and `models/` is bind-mounted from the root.
- `docs/` and `tests/` also appear as dependencies of this module. The evidence here doesn't say how they are used.

## Where to start

- `2brain.sh`: shows how the CLI is invoked and how the two modes (note and repo) are routed.
- `main.py` or `repo.py`, depending on the mode you care about. Each shows the argument surface and where control passes to `brain/` or `repo/`.

## Connected modules
```mermaid
flowchart LR
    m_scripts["scripts/"]
    m_docs["docs/<br/>10 files"]
    m_scripts_brain["scripts/brain/<br/>2 files"]
    m_scripts_repo["scripts/repo/<br/>28 files"]
    m_scripts_shared["scripts/shared/<br/>6 files"]
    m_tests["tests/<br/>31 files"]
    m_scripts --- m_docs
    m_scripts --- m_scripts_brain
    m_scripts --- m_scripts_repo
    m_scripts --- m_scripts_shared
    m_scripts --- m_tests
    style m_scripts stroke-width:3px
```

[[knowledge-hub_ROOT|/ (repository root)]] · [[knowledge-hub_docs|docs/]] · [[knowledge-hub_scripts_brain|scripts/brain/]] · [[knowledge-hub_scripts_repo|scripts/repo/]] · [[knowledge-hub_scripts_shared|scripts/shared/]] · [[knowledge-hub_tests|tests/]]

## Files
- `scripts/2brain.ps1` — Windows/PowerShell wrapper for the `2brain` tool (CPU/cloud, no GPU). It mirrors the shell version and targets the Windows compose file. It offers two modes: quick Obsidian note creation, and repository intelligence (graph, wiki, arch, map, query, and so on). Both run inside the `scripts` compose container. Behavior is preset-driven through `.env` (`PRESET_*` / `REPO_PRESET_*`), and `--preset NAME` overrides it.
- `scripts/2brain.sh` — Bash entry point for the `2brain` CLI (the "second-brain" tool of the knowledge-hub repo). It has two modes. **Note mode** writes structured Obsidian notes. **Repo mode** builds repository intelligence layers: graph, wiki, architecture and a visual map. The script only parses arguments and picks where to run. The work is done by Python (`main.py` for notes, `repo.py` for repo mode, both under the repo's `scripts/` directory), either in a container or on the host. It is meant to be aliased globally, as shown in its header comment (an `alias 2brain=...` pointing at this script inside a `knowledge-hub` checkout).
- `scripts/main.py` — Entry point for the `2brain` CLI, which creates structured Obsidian notes via an LLM. It parses CLI arguments, resolves the LLM target (provider and model), and dispatches to one invocation mode. These modes include generating from a topic, digesting a file, exploring or splitting into subtopics, reworking, merging, and adding `[[wikilinks]]`. It writes the resulting note(s) into the vault. The heavy logic lives in the `brain` and `shared` modules.
- `scripts/models.py` — Command-line manager for non-Ollama models. It currently supports only Whisper models (via `faster-whisper`). It can download, list, and delete them. Models are stored under `MODELS_PATH/whisper/`, which is bind-mounted from `./models` on the host.
- `scripts/ollama.sh` — A host-side management script for an Ollama server that runs in a container (Docker by default, or whatever `CONTAINER_ENGINE` names). It installs a host `ollama` command that forwards into the container, updates the image, repairs NVIDIA GPU access, and reports status. Models are stored in the host user's Ollama data directory, and the script never deletes them.
- `scripts/repo.py` — The `2brain` CLI entry point: a repository-intelligence pipeline that builds graph, wiki, architecture and visual-map layers for any codebase. It defines the argparse subcommands, resolves presets, credentials and run options, and dispatches each subcommand to a layer implementation under `scripts/repo/`. A bare `2brain <repo>` defaults to the `all` subcommand.

---
[[knowledge-hub_INDEX|← knowledge-hub index]]
