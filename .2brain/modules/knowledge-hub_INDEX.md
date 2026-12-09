---
tags:
  - 2brain
  - 2brain/index
  - project/knowledge-hub
type: index
modules: 8
updated: 2026-12-09T00:22:52.320305+00:00
---

# knowledge-hub

`knowledge-hub` appears to be a tooling and automation repository for managing a knowledge base. Most of its code lives under `scripts/`, which is split into `repo/` (the largest module, with 28 files), `brain/` and `shared/`. The `tests/` directory has 31 files and is the largest module overall. `docs/` holds documentation, `patches/` holds a small set of patch files, and the repository root has 6 top-level files.

## Module map
```mermaid
flowchart LR
    m_docs["docs/<br/>10 files"]
    m_patches["patches/<br/>4 files"]
    m_scripts["scripts/<br/>6 files"]
    m_scripts_brain["scripts/brain/<br/>2 files"]
    m_scripts_repo["scripts/repo/<br/>28 files"]
    m_scripts_shared["scripts/shared/<br/>6 files"]
    m_tests["tests/<br/>31 files"]
    m_root["/ (repository root)<br/>6 files"]
    m_docs --- m_scripts
    m_docs --- m_scripts_repo
    m_patches --- m_tests
    m_scripts --- m_scripts_brain
    m_scripts --- m_scripts_repo
    m_scripts --- m_scripts_shared
    m_scripts --- m_tests
    m_scripts_brain --- m_scripts_shared
    m_scripts_repo --- m_scripts_shared
    m_scripts_repo --- m_tests
    m_scripts_shared --- m_tests
```

## Modules
- [[knowledge-hub_docs|docs/]] — 10 files, 3 connected modules
- [[knowledge-hub_patches|patches/]] — 4 files, 1 connected module
- [[knowledge-hub_scripts|scripts/]] — 6 files, 6 connected modules
- [[knowledge-hub_scripts_brain|scripts/brain/]] — 2 files, 2 connected modules
- [[knowledge-hub_scripts_repo|scripts/repo/]] — 28 files, 4 connected modules
- [[knowledge-hub_scripts_shared|scripts/shared/]] — 6 files, 4 connected modules
- [[knowledge-hub_tests|tests/]] — 31 files, 4 connected modules
- [[knowledge-hub_ROOT|/ (repository root)]] — 6 files, 2 connected modules
