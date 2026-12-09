---
tags:
  - 2brain
  - 2brain/module
  - project/knowledge-hub
type: module
module: scripts/brain/
files: 2
updated: 2026-12-09T00:22:23.799809+00:00
---

# scripts/brain/

## Purpose

`scripts/brain/` is the code behind an Obsidian "second-brain" note generator. It has two jobs. It turns source files of various formats into plain text. It also defines what a finished note looks like: the prompts, the body rules, the TITLE/TAGS trailer and the YAML frontmatter. The module does not choose a provider or fetch content itself.

## Key parts

- **`builder.py`** holds the prompts and the note-construction logic. It sets the note structure and style, including body rules, the TITLE/TAGS trailer and the frontmatter produced by `build_frontmatter()`. It does not know which provider is used or where the source content comes from.
- **`readers.py`** converts files into plain-text strings. Its only public entry point is `read_source(path)`, which returns text whatever the file type. The format-specific readers are private and chosen through a dispatch table. Adding a new file type means adding a reader and a table entry, and `read_source()` itself stays unchanged.

## How it connects

The dependency graph links this module to `scripts/` and `scripts/shared/`. The files described here don't show what is used from either, so check the imports before relying on a specific relationship. Provider selection and content sourcing sit outside `builder.py` and `readers.py`, so they are handled elsewhere.

## Where to start

- **`builder.py`** if you want to change how notes look. Edit the prompts and `build_frontmatter()`.
- **`readers.py`** if you want to support a new input format. Start with `read_source()` and the dispatch table behind it.

## Connected modules
```mermaid
flowchart LR
    m_scripts_brain["scripts/brain/"]
    m_scripts["scripts/<br/>6 files"]
    m_scripts_shared["scripts/shared/<br/>6 files"]
    m_scripts_brain --- m_scripts
    m_scripts_brain --- m_scripts_shared
    style m_scripts_brain stroke-width:3px
```

[[knowledge-hub_scripts|scripts/]] · [[knowledge-hub_scripts_shared|scripts/shared/]]

## Files
- `scripts/brain/builder.py` — Holds the prompts and note-construction logic for the Obsidian "second-brain" note generator. It defines what a finished note looks like (body rules, TITLE/TAGS trailer, YAML frontmatter). It doesn't know which provider is used or where source content comes from. To change note structure or style, edit the prompts and `build_frontmatter()` here.
- `scripts/brain/readers.py` — Converts files of different formats into plain-text strings. Its only public entry point is `read_source(path)`. Callers get text back whatever the file type. Format-specific logic sits in private readers selected through a dispatch table, so supporting a new type never requires changing `read_source()`.

---
[[knowledge-hub_INDEX|← knowledge-hub index]]
