# Repo Context

_Canonical 2brain context source for AI editors._

## Core Artifacts
- `.2brain/graphify-out/GRAPH_REPORT.md` — structural and semantic code graph report
- `.2brain/EXECUTION.md` — runnable build/test/CI/migration knowledge
- `.2brain/llm-wiki/` — per-file machine-oriented pages, one per source file (page path = source path + `.md`)
- `.2brain/modules/` — human-oriented module notes, mirrored into Obsidian
- `.2brain/arch/` — component/topic pages with Mermaid diagrams
- `.2brain/repo-index.json` — semantic retrieval index backing `2brain query` (a query backend, not a document to open directly)

## Where to look

- **First contact with an unfamiliar codebase** → `.2brain/llm-wiki/OVERVIEW.md` for orientation, then `.2brain/modules/knowledge-hub_INDEX.md` for the module map.
- **Editing or reading a source file** → read `.2brain/llm-wiki/<path>.md` first (page path = source path + `.md`). It carries the file's purpose, key elements, graph neighbours, and gotchas not in the source.
- **"How is this structured?" / "where does X live?"** → `.2brain/arch/overview.md`, then the component page it points to.
- **"How do I run / build / test / deploy this?"** → `.2brain/EXECUTION.md`.
- **"How does X reach Y?" / "what depends on X?"** → `2brain structure <repo-path> path <fileA> <fileB>` or `show <file>` (JSON, from the dependency graph).
- **Anything else, or you don't know which file** → `2brain query <repo-path> "question"`.

Artifacts describe commit `b87b716bdf7ef7eb561120d05f0993aaee646cda`. Before relying on a wiki page, check its source: `git diff --quiet b87b716bdf7ef7eb561120d05f0993aaee646cda -- <file>` (and `git status` for uncommitted edits). Changed → prefer the source for that file and say so. Unchanged → trust the page.

## Most-used code
Change these with care — widely depended on:
- `LlmTarget` (122 edges)
- `UserError` (57 edges)
- `FakeLlm` (40 edges)
- `Graph` (33 edges)
- `_generate()` (31 edges)
- `KnownFiles` (29 edges)
- `_page()` (26 edges)
- `CheckKind` (23 edges)
- `generate()` (22 edges)
- `Scope` (21 edges)

## Cross-cutting flows
- 2brain Pipeline: Graph → Wiki → Arch
- Floorplan Third-Party Integration (fetch + run isolation)
- 2brain Pipeline Data Flow (Layer Dependencies)
- Incremental Refresh Mechanisms (Wiki + Arch + Modules)
- Semantic Retrieval Stack (TF-IDF + PRF + Corpus)
- 2brain Three-Layer Pipeline (graph → wiki → arch)
- AI Editor Bridge Files (all reference REPO_CONTEXT.md)
- Model Provider Presets (ollama, openai, anthropic, claude-code, copilot-cli)
- Three LLM-Backed Documentation Layers
- LLM Provider Ecosystem via call_llm
- Preset Fallback Hierarchy
- 2brain map container pipeline
- LLM provider dispatch table
- Third-party tools consuming LLM providers directly
- 2brain Build Pipeline (graph → wiki → arch → map)
- 2brain CLI Query Interface
- 2brain Documentation Artifacts

## Index Metadata
- Provider: `claude-code`
- Model: `claude-sonnet-5-5`
- Index revision: `ff83d78d531d336e480df3974db6f140b9cef47cc5a35031196bf87960df263c`
- Indexed chunks: `1236`
- Memory entries: `0`

## Query
- Semantic query: `2brain query <repo-path> "your question" --top-k 5`
- Structure (how things connect, JSON): `2brain structure <repo-path> overview`, `find <words>`, `show <file-or-symbol>`, `path <from> <to>`
- Add durable memory: `2brain remember <repo-path> "fact/decision/runbook" --kind fact`

