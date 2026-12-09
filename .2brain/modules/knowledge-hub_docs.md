---
tags:
  - 2brain
  - 2brain/module
  - project/knowledge-hub
type: module
module: docs/
files: 10
updated: 2026-12-09T00:22:05.376054+00:00
---

# docs/

## Purpose

`docs/` holds the user-facing documentation for `2brain`, a tool that reads a repository once and writes deterministic artifacts into `.2brain/*`, plus an optional editor bridge file for the chosen AI target. That way later AI coding sessions start already knowing the repo. The pages cover the motivation, usage, internals, and setup of the model backends.

## Key parts

- **Overview and motivation**
  - `2brain-why.md` explains the problem: every AI session starts from zero and has to re-read the codebase.
  - `2brain-quick.md` describes it as a personal knowledge base that grows as you learn.
  - `tour.md` walks through what appears in `.2brain/` and the map after you run `2brain <repo>`.
- **Usage and reference**
  - `2brain.md` covers the commands, examples, and the generated `.2brain/*` artifacts.
  - `after-use.md` describes the follow-up step after a run.
- **Internals**
  - `2brain-internals.md` explains the moving parts, how incremental refresh is decided, and how staleness is detected.
  - `graph-map.md` documents the map step. It is the last step of `all`, and `--no-map` skips it.
- **Model and provider setup**
  - `presets.md` explains presets, which are named `provider:model` pairs defined in `.env`.
  - `ollama.md` covers running Ollama only inside the `ollama` container, with models stored in `~/.ollama` on the host and bind-mounted in.
  - `copilot-only.md` covers the case where you only have a GitHub Copilot subscription.

## How it connects

The docs describe the tool whose code lives elsewhere. The listed dependencies are the repository root, `scripts/`, and `scripts/repo/`. The pages reference the root-level setup, such as `.env` presets and the `ollama` container, and the commands those scripts implement. The supplied evidence doesn't say which script implements which feature, so check the scripts themselves for that.

## Where to start

- `2brain-quick.md` or `2brain-why.md` for what the tool is and why it exists.
- `tour.md` for what a run produces, then `2brain.md` for commands.
- `2brain-internals.md` once you need to know how refresh and staleness work.

## Connected modules
```mermaid
flowchart LR
    m_docs["docs/"]
    m_scripts["scripts/<br/>6 files"]
    m_scripts_repo["scripts/repo/<br/>28 files"]
    m_docs --- m_scripts
    m_docs --- m_scripts_repo
    style m_docs stroke-width:3px
```

[[knowledge-hub_ROOT|/ (repository root)]] · [[knowledge-hub_scripts|scripts/]] · [[knowledge-hub_scripts_repo|scripts/repo/]]

## Files
- `docs/2brain-internals.md` — This document explains *how* `2brain` works under the hood: what the moving parts are, how they combine, how incremental refresh is decided, and how staleness is detected. If you just want commands and examples, read **[2brain.md](2brain.md)** instead.
- `docs/2brain-quick.md` — What it is:** a personal knowledge base that grows automatically as you learn things.
- `docs/2brain-why.md` — The one-line answer:** every AI coding session starts from zero — it has to read your codebase before it can help. `2brain` does that reading once, so every future session (and every future you) starts already knowing the repo, instead of re-discovering it from scratch each time.
- `docs/2brain.md` — What it is:** deterministic repository artifacts generated inside the repo (`.2brain/*`) plus one optional editor bridge file for your selected AI target.
- `docs/after-use.md` — One command:
- `docs/copilot-only.md` — The situation this covers:** you have a **GitHub Copilot subscription** (for
- `docs/graph-map.md` — Status: implemented; it is the last step of `all` (`--no-map` skips it). Everything below says what was run;
- `docs/ollama.md` — Ollama runs **only** inside the `ollama` container (image `ollama/ollama:latest`). No Ollama is installed on the host. Models live in `~/.ollama` on the host and are bind-mounted into the container, so they survive any container update or recreate.
- `docs/presets.md` — A **preset** is just a named `provider:model` pair you define in `.env`. That's
- `docs/tour.md` — You ran `2brain <repo>`. Now there is a `.2brain/` folder and a map. What is in them, and what do you do with them?

---
[[knowledge-hub_INDEX|← knowledge-hub index]]
