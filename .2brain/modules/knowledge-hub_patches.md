---
tags:
  - 2brain
  - 2brain/module
  - project/knowledge-hub
type: module
module: patches/
files: 4
updated: 2026-12-09T00:22:11.929472+00:00
---

# patches/

## Purpose

`patches/` holds build-time patches for two vendored third-party packages, CodeBoarding and graphify. The scripts image installs each package, and a patch script then edits the installed copy. The patches change behaviour that matters to 2brain, such as context-window limits and name collisions. Each patch script is built so that an upstream release that moves its anchors fails the build, rather than silently shipping stock behaviour.

## Key parts

- **`codeboarding/apply.py`**: the patcher for CodeBoarding.
  - `Dockerfile.scripts` runs it with CodeBoarding's own interpreter right after install.
  - Each patch is an exact-text replacement that must match exactly once.
  - Re-running on an already patched tree is a no-op.
  - Its anchors were verified against CodeBoarding 0.13.8 and 0.13.10.
- **`codeboarding/context_budget.py`**: installed into CodeBoarding's venv as `codeboarding_context_budget` and wired in as a `create_agent` middleware.
  - It keeps the ReAct agent's conversation inside the model's real context window, for example a 32k local Ollama server.
  - Without it, accumulated tool results make Ollama silently drop the oldest tokens, including the system prompt and the task.
  - The turn then comes back empty or as a 500, and CodeBoarding retries the whole component.
- **`codeboarding/unique_names.py`**: installed into CodeBoarding's venv as `codeboarding_unique_names` and called from `finalize_for_save`.
  - It makes component names in the analysis tree unique.
  - CodeBoarding uses names as keys for page filenames, Mermaid node ids and the id→name map behind relations.
  - A child that reuses its parent's name would otherwise cause an "Output filename collision" in `render_docs()` and silently merge diagram nodes.
- **`graphify/apply.py`**: a build-time patcher for the pinned `graphifyy==0.9.13`, run by the scripts image's Dockerfile with that image's interpreter.
  - It edits the installed `dedup.py` so that same-ID nodes from different source files are collapsed without losing metadata.
  - It also stops graphify recommending a harmful workaround.

## How it connects

The listed dependency is `tests/`. The provided material does not say how the two relate, so I can't describe the link beyond that listing. The only other connection the material supports is the Docker build: `Dockerfile.scripts` and the scripts image's Dockerfile invoke the `apply.py` scripts after installing the packages.

## Where to start

Read `patches/codeboarding/apply.py` first. It shows the exact-match-once patching approach and how the helper modules are installed and wired in. Then read `context_budget.py` or `unique_names.py` for the behaviour each one adds.

## Connected modules
```mermaid
flowchart LR
    m_patches["patches/"]
    m_tests["tests/<br/>31 files"]
    m_patches --- m_tests
    style m_patches stroke-width:3px
```

[[knowledge-hub_tests|tests/]]

## Files
- `patches/codeboarding/apply.py` — Build-time patcher for the vendored CodeBoarding package. `Dockerfile.scripts` runs it with CodeBoarding's own interpreter right after install. Each patch is an exact-text replacement that must match exactly once, so a CodeBoarding release that moves an anchor fails the build instead of silently shipping stock behaviour. Re-running on an already patched tree is a no-op. The anchors were verified against CodeBoarding 0.13.8 and 0.13.10.
- `patches/codeboarding/context_budget.py` — A 2brain patch for CodeBoarding's ReAct agent loop. It keeps the conversation inside the model's real context window (for example a local Ollama server, which is typically 32k). Without it, tool results accumulate until Ollama silently drops the oldest tokens, including the system prompt and the task. The turn then comes back empty or as a 500, and CodeBoarding retries the whole component. The file is installed into CodeBoarding's venv as `codeboarding_context_budget` by `patches/codeboarding/apply.py` and wired in as a `create_agent` middleware.
- `patches/codeboarding/unique_names.py` — Guarantees that component names in CodeBoarding's analysis tree are unique. CodeBoarding uses display names as unique keys for rendered page filenames, Mermaid node ids and the id→name map behind relations. The LLM supplies those names and nothing makes them unique, so a child reusing its parent's name causes an "Output filename collision" in `render_docs()` and silently merges diagram nodes. This 2brain patch is installed into CodeBoarding's venv as `codeboarding_unique_names` by `patches/codeboarding/apply.py` and is called from `finalize_for_save`.
- `patches/graphify/apply.py` — Build-time patch script that edits the pinned `graphifyy==0.9.13` package after it is installed. It is run by the scripts image's Dockerfile with that image's interpreter. It changes the installed graphify package's `dedup.py` so that same-ID nodes extracted from different source files are collapsed without losing metadata, and so graphify stops recommending a harmful workaround.

---
[[knowledge-hub_INDEX|← knowledge-hub index]]
