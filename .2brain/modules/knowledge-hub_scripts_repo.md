---
tags:
  - 2brain
  - 2brain/module
  - project/knowledge-hub
type: module
module: scripts/repo/
files: 28
updated: 2026-12-09T00:22:35.170770+00:00
---

# scripts/repo/

## Purpose

`scripts/repo/` is the per-repository pipeline behind 2brain. It extracts a dependency graph with graphify and layers documentation on top: a per-file wiki, a module tier, an architecture layer and a visual map. It then folds everything into a semantic index, a memory report and a repo context file. AI assistants read that context through bridge files. Generated output goes under `<repo>/.2brain/` (`OUT_DIR`), and the module tier and architecture pages can be mirrored into an Obsidian vault.

## Key parts

- **Graph extraction and data**
  - `graphify.py` wraps the pinned third-party extractor, so all graphify-specific CLI and env details live in one place.
  - `graph_labels.py` stamps community names onto every node of `graph.json` right after extraction.
  - `graph_data.py` is the single reader of `graph.json`. It offers raw primitives and a typed `Graph` model, and it tolerates key differences between graphify versions.
  - `graph_query.py` serves the structural queries `overview`, `find`, `show` and `path` as pure functions.
- **Documentation layers**
  - `llm_wiki.py` writes one machine-facing page per documentable file, plus an overview. Pages are skipped when content hashes are unchanged, so those pages cost no LLM call.
  - `validate.py` checks generated wiki pages against known facts and names the errors so the model can fix just those.
  - `modules.py` writes the human-facing module notes and an INDEX hub. This is the tier mirrored into the vault.
  - `arch.py` wraps CodeBoarding to produce architecture pages and Mermaid diagrams. It is opt-in and expensive.
  - `execution.py` writes `EXECUTION.md` with run, build and test metadata.
  - `scope.py` reads `.2brainignore` to decide which files get documented. It does not filter graph extraction.
- **Commands and orchestration**
  - `commands.py` implements `wiki`, `arch` and `all`.
  - `layers.py` defines `build_layers` and the shared tail: memory report, index, repo context and injection files. It also holds the `run_*` commands for graph, reindex, remember, structure and query.
  - `options.py` resolves the AI target and the vault-mirroring choice.
  - `presets.py` resolves the `(provider, model)` pair per layer from `PRESET_<NAME>` env entries.
  - `summary.py` collects labelled lines and prints one closing summary.
- **Memory, index and AI context**
  - `memory.py` stores durable entries in `repo-memory.json` and mirrors them to `REPO_MEMORY.md`.
  - `index.py` builds and queries the TF-IDF index (`repo-index.json`) used by `2brain query`.
  - `injection.py` writes the bridge files for Claude, Copilot and Cursor, plus `.gitattributes`, `.gitignore` and `.graphifyignore`.
- **Visual map and viewing**
  - `map_command.py` implements `2brain map`.
  - `floorplan.py` fetches and runs the pinned Floorplan tool.
  - `graph_map.py` converts modules and wiki pages into Floorplan's inputs.
  - `mermaid_asset.py` fetches, verifies and caches the Mermaid library.
  - `html_view.py` writes HTML twins of the Markdown pages.
  - `start_page.py` writes the `2BRAIN.html` entry page.
- **State, git and hooks**
  - `state.py` owns `.2brain-state.json` and the commit baseline.
  - `git.py` holds the shared `git` subprocess wrappers.
  - `hook.py` implements `2brain hook` and the optional post-commit staleness warning. The hook never blocks a commit.
  - `vault.py` holds the shared Obsidian vault detection, repo naming and copy-and-prune helpers used by `modules.py` and `arch.py`.

## How it connects

- `scripts/` is the parent CLI layer. The `2brain` commands (`graph`, `wiki`, `arch`, `map`, `structure`, `query`, `check`, `hook`) dispatch into this package. Only the CLI entry point turns a `UserError` into an exit.
- `scripts/shared/` is a dependency of this module. The files provided here don't name what it supplies.
- `tests/` exercises this module. The pure modules (`graph_query.py`, `graph_map.py`, `validate.py`) are written so tests can compare plain return values directly.
- `docs/` is linked in the dependency graph. The files provided here don't say what the relationship is.

## Where to start

- `layers.py` shows how artifacts are assembled into the shared tail that every command ends with.
- `commands.py` shows how `wiki`, `arch` and `all` are sequenced (graph → wiki → arch → map).
- `graph_data.py` is worth reading for the graph model that the query, map and wiki code all build on.

## Connected modules
```mermaid
flowchart LR
    m_scripts_repo["scripts/repo/"]
    m_docs["docs/<br/>10 files"]
    m_scripts["scripts/<br/>6 files"]
    m_scripts_shared["scripts/shared/<br/>6 files"]
    m_tests["tests/<br/>31 files"]
    m_scripts_repo --- m_docs
    m_scripts_repo --- m_scripts
    m_scripts_repo --- m_scripts_shared
    m_scripts_repo --- m_tests
    style m_scripts_repo stroke-width:3px
```

[[knowledge-hub_docs|docs/]] · [[knowledge-hub_scripts|scripts/]] · [[knowledge-hub_scripts_shared|scripts/shared/]] · [[knowledge-hub_tests|tests/]]

## Files
- `scripts/repo/arch.py` — Generates the "architecture layer" for 2brain: narrative component pages and Mermaid diagrams describing a repo's main subsystems and how they interact. It sits above the per-file wiki (`scripts/repo/llm_wiki.py`). It wraps CodeBoarding (MIT-licensed static analysis plus LLM reasoning). It is opt-in and expensive, run via `2brain arch <repo>` and never by `2brain graph`. Pages are mirrored into `<OUT_DIR>/arch/`, where the semantic index folds them in and they surface through `2brain query` and the repo context file.
- `scripts/repo/commands.py` — Implements the layer commands that call an LLM: `wiki`, `arch`, and `all` (graph → wiki → arch → map). Each command resolves what to do, runs its generator, folds the result into the shared tail in `scripts/repo/layers.py`, optionally mirrors into the vault, then reports. Failures are raised as `UserError`. Only the CLI entry point turns that into an exit.
- `scripts/repo/execution.py` — Extractor for the 2brain tool that gathers practical "how do I run/build/test this repo" metadata. It writes the result as a markdown summary to `<repo>/<config.OUT_DIR>/` under the filename `EXECUTION.md`. Sources are package scripts, Makefile targets, pyproject scripts, CI workflow commands, migration locations and tool hints, compose files, and `.env-example`.
- `scripts/repo/floorplan.py` — Fetches and runs Floorplan, a third-party Node tool, for the repo map feature. The code is pinned to one full 40-char commit SHA and is never vendored. It is fetched at run time into a per-user cache directory. A checkout that doesn't match the pin is rejected before `node` runs. The scripts it runs are `scan.mjs` and `build.mjs`, and neither needs AI.
- `scripts/repo/git.py` — Thin wrappers over the `git` CLI, shared by every layer that asks git a question. It centralizes the subprocess call so the capture flags and the convention that a non-zero exit code is an answer, not an error, live in one place.
- `scripts/repo/graph_data.py` — Single reader for graphify's `graph.json`, shared by everything that needs the graph. It offers two views: raw, defensive primitives (used by `llm_wiki` to build file sets and adjacency) and a typed `Graph` model with labels, communities and relations (used by structural queries). Parsing tolerates key-name differences between graphify versions, and malformed nodes or edges are skipped instead of raising. It uses only the stdlib, so `2brain structure` can run on the host without the container.
- `scripts/repo/graph_labels.py` — Stamps graphify's community names onto every node of `graph.json`. Graphify keeps the real names in a sidecar (`.graphify_labels.json`), but its `update` path rewrites `graph.json` without them. Most nodes then have no `community_name`, and the few that do carry stale extraction-time hints. This step runs once, right after graphify, so every reader of `graph.json` (e.g. `2brain structure`, the map converter) sees the same names. It uses only the standard library, plus `read_graph_data` from `repo.graph_data`.
- `scripts/repo/graph_map.py` — Converts the repo's module tier and wiki pages into the two inputs Floorplan's builder reads: `architecture.json` (one node per module, claimed by directory glob) and `descriptions/*.json` (one sentence per file). Floorplan already scans imports and symbols itself, so this file supplies only what it can't infer: which directories form modules and what they do. Nothing is invented. A module or file with no summary gets none, and Floorplan falls back to its own generated names. The module is pure, with no file, git or process I/O.
- `scripts/repo/graph_query.py` — Structural queries over graphify's graph: `overview`, `find`, `show`, and `path`. Text search can say what something is about but not how X reaches Y, so these lookups let an agent answer that without grepping. Every function is pure over a `Graph` and returns plain dicts, so the CLI can print them as JSON and tests can compare them directly. The module uses only the stdlib, so it runs on the host.
- `scripts/repo/graphify.py` — Wraps the pinned third-party `graphify` graph extractor. It runs graphify as a subprocess, then tidies its output. All graphify-specific behavior is kept in this module: command lines, env vars, and the advice text it renders. graphify ships often and has made breaking CLI changes, so this isolates the exposure.
- `scripts/repo/hook.py` — Implements the `2brain hook` command and the end-of-run install offer for a post-commit "staleness" hook. The hook prints a warning when the generated `.2brain/` artifacts have fallen behind the code. It never blocks or alters a commit, and it never overwrites a hook file it didn't write.
- `scripts/repo/html_view.py` — Writes browser-viewable `.html` twins of the human-read Markdown pages (overview, module notes, architecture, execution, graph report) under `<OUT_DIR>/view/`, mirroring the folder layout so relative links keep working. Browsers show `.md` as plain text, so Mermaid diagrams would otherwise appear as code. Per-file wiki pages are machine-oriented and are not copied.
- `scripts/repo/index.py` — Builds and serves a lightweight TF-IDF semantic index over 2brain's generated artifacts and durable repo memory. The index is stored as `repo-index.json` under `OUT_DIR`. `2brain query` uses it to retrieve passages by cosine similarity.
- `scripts/repo/injection.py` — Writes small "bridge" instruction files for Claude, Copilot and Cursor. These files point assistants at the generated `<OUT_DIR>/REPO_CONTEXT.md`, so responses are grounded in the latest 2brain artifacts. The module also writes repo-hygiene files (`.gitattributes`, `.gitignore`, and `.graphifyignore`). `.graphifyignore` is written only when git's own ignore rules don't already cover the generated directories, so graphify doesn't re-ingest generated Markdown as source.
- `scripts/repo/layers.py` — Defines the graph-side layers of the repo pipeline and the shared "tail" every layer ends with. `build_layers` folds whatever artifacts exist into the memory report, semantic index, repo context and AI-target injection files, all stamped with a single commit. The `run_*` functions are the commands that end in that tail: graph, reindex, remember, structure and query. The wiki and arch commands in `scripts/repo/commands.py` reuse the same tail.
- `scripts/repo/llm_wiki.py` — Generates the "living wiki" for a repository. It turns graphify's dependency graph into one Markdown page per documentable source file, plus a top-level overview page, under `<repo>/<config.LLM_WIKI_DIR>`. The pages are written for machines: the semantic index and the repo context file use them so an AI can answer a question without opening the file. Incrementality is the core design. The only inputs to the skip decision are content hashes, so unchanged pages cost no LLM call.
- `scripts/repo/map_command.py` — Implements `2brain map`: builds a visual, browsable map of a repository using a pinned Floorplan checkout. It is the last step of `all` (skipped with `--no-map`) and can also run alone. Output goes under `<repo>/.2brain/map/` (`config.MAP_DIR`), with `index.html` as the result. No server is started.
- `scripts/repo/memory.py` — Durable, repository-scoped memory storage for 2brain. Entries are persisted to `<OUT_DIR>/repo-memory.json` inside the target repo and mirrored to a markdown report (`<OUT_DIR>/REPO_MEMORY.md`, written into the target repo's output directory) for human inspection.
- `scripts/repo/mermaid_asset.py` — Keeps the Mermaid diagram library on disk so browser pages can draw diagrams offline. It downloads one pinned Mermaid version, checks it against a pinned SHA-384 hash, and caches it per user. It then copies it next to the generated map. Nothing here runs Mermaid. It is only fetched, verified, and placed for the browser to load later.
- `scripts/repo/modules.py` — Builds the human-facing "module tier" of the 2brain wiki. It writes one Markdown note per meaningful directory (about 20–30 for a large repo, not about 900), plus an INDEX hub note. The notes are linked along real dependency-graph edges and written to `<repo>/<OUT_DIR>/modules/`. This is the only documentation tier mirrored into the Obsidian vault. The per-file llm-wiki pages stay machine-facing.
- `scripts/repo/options.py` — Defines the run options shared by the `wiki`, `arch` and `all` commands, and resolves three choices before a run starts: the AI target, whether to mirror into the vault, and (per the module docstring) which layer targets to use. Only the first two resolvers are present in this file.
- `scripts/repo/presets.py` — Resolves which `(provider, model)` pair a processing layer (graph, wiki, arch) runs on. A preset is a named `provider:model` entry defined in `.env` as `PRESET_<NAME>=...`. Resolution order is the `--preset` argument, then the layer's env var chain, then the active default.
- `scripts/repo/scope.py` — Defines the path scope for 2brain: which files in a target repo the pipeline may document. The scope lives in a hand-editable `.2brainignore` at the target repo root, so it can be inspected and version-controlled with the code. It filters only *documentation* (which files get a wiki page, and so what reaches the vault and Obsidian graph). It deliberately does not filter graphify extraction, so the dependency graph stays complete.
- `scripts/repo/start_page.py` — Generates `2BRAIN.html`, a single self-contained HTML start page in the repo root. It links the Markdown notes and visual map that 2brain builds. A person can double-click it in a file manager instead of knowing about `.2brain/`. It uses no script and no network. Links are relative, and only targets that exist get a link.
- `scripts/repo/state.py` — Owns the run-state file (`<repo>/.2brain/.2brain-state.json`) and the git baseline it pins. The file records which commit the graph was built at, so `2brain check` and the post-commit hook can measure how far the repo has drifted. All reading, writing, and "what changed since then" logic lives here.
- `scripts/repo/summary.py` — Collects labelled lines while the three run layers execute and prints them once as a closing summary block. Without it, the only way to see what happened in a full run is to scroll back through hundreds of progress lines.
- `scripts/repo/validate.py` — Validates a generated wiki page against facts the wiki already holds (page text, source file content, graph neighbors, repo file list). Small local models drift from the page template and invent symbols, so each error is named with the closest real answer. The model can then fix only those errors in one more round instead of the page being regenerated blind. All checks are pure.
- `scripts/repo/vault.py` — Shared helpers for mirroring 2brain-generated Markdown into an Obsidian vault. Both the module layer (`scripts/repo/modules.py`) and the architecture layer (`scripts/repo/arch.py`) write pages into `vault/Projects/<repo-name>/Generated/...`. This file holds the logic they share: vault detection, repo naming, and copy-and-prune of Markdown directories.

---
[[knowledge-hub_INDEX|← knowledge-hub index]]
