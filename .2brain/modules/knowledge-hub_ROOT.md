---
tags:
  - 2brain
  - 2brain/module
  - project/knowledge-hub
type: module
module: / (repository root)
files: 6
updated: 2026-12-09T00:21:59.422460+00:00
---

# / (repository root)

## Purpose

The repository root holds the project manifest, container definitions, and top-level guidance for `knowledge-hub`, a "second-brain stack" (v0.2.0, Python >=3.12). It covers two jobs: vault ingestion (`2brain -q`) and repo graph/wiki generation (`2brain`). The README describes it as one command with two modes that externalize memory. It is local-first on Ollama, with optional paid Anthropic/OpenAI presets for heavier jobs.

## Key parts

- **`README.md`**: Project overview. It covers the one-command, two-mode design and the local-first stance with optional paid presets.
- **`CLAUDE.md`**: Contributor guidance. Its one stated rule is that SOLID principles must be applied.
- **`PLAN.md`**: Working plan. Its goal is to fix what would waste or spoil a ~20 h first run on a large repo.
- **`pyproject.toml`**: Manifest for `knowledge-hub`. It declares the runtime dependencies, a host-side `dev` extra, and the pytest and ruff configuration.
- **`docker-compose.yml`**: Two-container stack for Linux with Podman or Docker.
  - `ollama` is a GPU-backed local LLM server.
  - `scripts` is an on-demand Python tool container that talks to `ollama` and to a mounted vault.
- **`docker-compose.windows.yml`**: A standalone, CPU-only replacement for `docker-compose.yml` for Windows hosts without an NVIDIA GPU. It is not an override. Compose appends list fields such as `devices` and `volumes` across files, so an override couldn't remove the base file's GPU request or Linux bind mount.

## How it connects

- **`scripts/`**: The `scripts` container in the compose files is the Python tool container that runs this code against Ollama and the mounted vault. The packaging and tooling config in `pyproject.toml` applies to it.
- **`docs/`**: Linked in the dependency graph. The root files here are the entry-level documentation, and `docs/` is the related documentation module.

## Where to start

- **`README.md`**: Read it first for what the tool does, its two modes, and how local and paid backends fit together.
- **`docker-compose.yml`**: Read it next to see how the stack runs. Windows users without an NVIDIA GPU should read `docker-compose.windows.yml` instead.

## Connected modules
```mermaid
flowchart LR
    m_root["/ (repository root)"]
    m_docs["docs/<br/>10 files"]
    m_scripts["scripts/<br/>6 files"]
    m_root --- m_docs
    m_root --- m_scripts
    style m_root stroke-width:3px
```

[[knowledge-hub_docs|docs/]] · [[knowledge-hub_scripts|scripts/]]

## Files
- `CLAUDE.md` — MUST apply SOLID principles.
- `PLAN.md` — Goal: fix what would waste or spoil a ~20 h first run on a large repo.
- `README.md` — One command, two modes, that externalize memory. Local-first (Ollama), with optional paid Anthropic/OpenAI presets for heavier jobs.
- `docker-compose.windows.yml` — A standalone, CPU-only Docker Compose definition of the knowledge-hub (2brain) stack for Windows hosts without an NVIDIA GPU. It is a full replacement for `docker-compose.yml`, not an override. Compose appends list fields such as `devices` and `volumes` across files, so an override couldn't remove the base file's GPU request or Linux bind mount.
- `docker-compose.yml` — Defines the two-container stack for the knowledge-hub project on Linux with Podman or Docker. `ollama` is a GPU-backed local LLM server. `scripts` is an on-demand Python tool container that talks to it and to a mounted vault.
- `pyproject.toml` — Project manifest for `knowledge-hub` (v0.2.0), a "second-brain stack" covering vault ingestion (`2brain -q`) and repo graph/wiki generation (`2brain`). It declares runtime dependencies, a host-side `dev` extra, and the configuration for pytest and ruff. It requires Python >=3.12.

---
[[knowledge-hub_INDEX|← knowledge-hub index]]
