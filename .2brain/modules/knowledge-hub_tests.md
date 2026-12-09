---
tags:
  - 2brain
  - 2brain/module
  - project/knowledge-hub
type: module
module: tests/
files: 31
updated: 2026-12-09T00:22:50.343299+00:00
---

# tests/

## Purpose

`tests/` is the pytest suite for 2brain. It deliberately covers only pure logic: how files are grouped into modules, how the scope filter decides what gets documented, and how graphify's JSON is parsed. These parts decide what the expensive LLM layers are asked to do, so a bug there is the most likely and the most costly. The suite needs no network and no running model. Where something external is involved, such as the LLM, git calls or the container engine, it is stubbed, monkeypatched or sandboxed.

## Key parts

- **Shared setup**: `conftest.py` holds the shared pytest fixtures.
- **Scope and grouping**: `test_scope.py` covers the `.2brainignore` filter. `test_modules.py` and `test_graph_map.py` cover file grouping, lifting dependency edges to module level, summaries and Mermaid, and the conversion to Floorplan's input format.
- **Graph parsing and queries**: `test_llm_wiki_graph.py` (graphify `graph.json` shapes, page paths, frontmatter, freshness), `test_graph_data`/`test_graph_query.py`, `test_graph_labels.py` and `test_semantic_query.py`. `test_index.py` covers corpus construction and chunking for the semantic index.
- **LLM layers and validation**: `test_generate_layers.py` pins what `llm_wiki.generate` and `modules.generate` write, skip and prune, with the LLM stubbed. `test_validate.py` covers page validation and the correction loop. `test_providers.py`, `test_model_size.py` and `test_preflight.py` cover provider dispatch and local fallback, weak-model warnings, and credential preflight and state readers.
- **Architecture, execution and third-party code**: `test_arch.py` (CodeBoarding driver), `test_codeboarding_names.py` (the unique-name patch), `test_execution.py` and `test_execution_parsers.py` (compose/env/migration extraction and the hand-rolled YAML/TOML readers), `test_floorplan.py` (pinned-commit verification) and `test_mermaid_asset.py` (SRI hash checks).
- **CLI, state and orchestration**: `test_repo_cli.py`, `test_cli_commands.py` (keeps the argparse parser, `_HANDLERS`, `2brain.sh` and `2brain.ps1` in agreement), `test_all_map_step.py`, `test_noninteractive.py`, `test_config.py`, `test_memory.py` and `test_wrapper_map.py` (runs `2brain.sh` against a fake container engine).
- **Output artifacts**: `test_injection.py` (editor-assistant context text), `test_html_view.py`, `test_start_page.py` and `test_hook.py` (post-commit hook, using real git repos).

## How it connects

- **`scripts/repo/`**: most tests import from the `repo` package, for example `scope`, `llm_wiki`, `index`, `injection`, `hook`, `validate`, `state` and `layers`.
- **`scripts/shared/`**: `test_config.py`, `test_model_size.py` and `test_providers.py` test `shared.config`, `shared.model_size` and `shared.providers`.
- **`scripts/`**: tests exercise `scripts/repo.py` (the parser, `_HANDLERS` and the `modules` tier), `execution`, `commands.run_all`, and the wrappers `scripts/2brain.sh` and `scripts/2brain.ps1`.
- **`patches/`**: `test_codeboarding_names.py` tests `patches/codeboarding/unique_names.py` using lightweight stand-in objects.

## Where to start

- `conftest.py`: it explains the suite's scope and philosophy, and provides the shared fixtures.
- `test_scope.py` or `test_modules.py`: they are representative examples of the pure-logic tests that guard what the LLM layers are asked to document.

## Connected modules
```mermaid
flowchart LR
    m_tests["tests/"]
    m_patches["patches/<br/>4 files"]
    m_scripts["scripts/<br/>6 files"]
    m_scripts_repo["scripts/repo/<br/>28 files"]
    m_scripts_shared["scripts/shared/<br/>6 files"]
    m_tests --- m_patches
    m_tests --- m_scripts
    m_tests --- m_scripts_repo
    m_tests --- m_scripts_shared
    style m_tests stroke-width:3px
```

[[knowledge-hub_patches|patches/]] · [[knowledge-hub_scripts|scripts/]] · [[knowledge-hub_scripts_repo|scripts/repo/]] · [[knowledge-hub_scripts_shared|scripts/shared/]]

## Files
- `tests/conftest.py` — Shared pytest fixtures for the test suite. Its module docstring states that the suite deliberately covers only pure logic: how files are grouped into modules, how the scope filter decides what is documented, and how graphify's JSON is parsed. These parts decide what the expensive LLM layers are asked to do, so a bug there is most likely and most costly. They can be tested without a network or a running model.
- `tests/test_all_map_step.py` — Tests that the `all` command (`commands.run_all`) runs the map as its final step, and that a map failure doesn't discard the other layers' work. A failed map still prints the summary and only changes the exit code to non-zero.
- `tests/test_arch.py` — Unit tests for the architecture layer (`arch`, imported from `repo`), which drives CodeBoarding. They cover baseline detection for incremental runs, context-window env configuration, duration estimates, step parsing of CodeBoarding logs, detection of "requires full analysis" output, and plan-mode provider validation.
- `tests/test_cli_commands.py` — Guards against drift in the CLI subcommand list. The list exists in four places: the argparse parser in `scripts/repo.py` (the source of truth), its `_HANDLERS` table, and the two shell wrappers `scripts/2brain.sh` and `scripts/2brain.ps1`. The wrappers run before Python is available, so they keep their own hard-coded lists. These tests fail when any of them diverges.
- `tests/test_codeboarding_names.py` — Unit tests for the unique-name patch in `patches/codeboarding/unique_names.py`. CodeBoarding uses component names as unique keys (page filenames, Mermaid ids, relation lookup), so an LLM repeating a name crashed `render_docs()`. These tests pin the patch's pure logic using lightweight stand-in objects instead of real CodeBoarding types.
- `tests/test_config.py` — Unit tests for the generated-path bookkeeping in `shared.config`. They check that files a 2brain run writes itself count as "generated" (so they don't register as source changes), while the scope file does not, because editing it is a real reason to re-run the wiki.
- `tests/test_execution.py` — Tests for the container-runtime and quick-command extraction performed by the `execution` module. It covers parsing of compose files, required-env extraction from `.env-example`, compose file discovery, migration discovery, and the content of the generated execution document written by `generate()`.
- `tests/test_execution_parsers.py` — Characterization tests for the hand-rolled, line-based YAML/TOML readers in `execution.py` and for its Markdown renderer. PyYAML is deliberately not used in the host-side script, so these tests pin what the readers do with YAML shapes real repos use. They also pin the shapes the readers intentionally do not understand.
- `tests/test_floorplan.py` — Unit tests for the floorplan module, which fetches and runs scripts from a pinned "floorplan" checkout. The tests check that the pinned commit is verified before any third-party code runs. They cover the pin format, checkout reuse, fetching, and script execution. Git and subprocess calls are monkeypatched, so no network or real git is needed.
- `tests/test_generate_layers.py` — Characterization tests for the two wiki generators, `llm_wiki.generate` and `modules.generate`. With the LLM stubbed, they pin what the generators write, skip and prune. The point is to let the generators' internals be restructured, and the provider/model threaded through explicitly, without changing behaviour.
- `tests/test_graph_labels.py` — Tests for `repo.graph_labels`, which copies graphify's sidecar community names onto `graph.json` nodes. The fixture mirrors a real `graphify update` run. Code nodes have a community id but no name. One concept node has a stale, wrong name hint. The sidecar names every community.
- `tests/test_graph_map.py` — Unit tests for `repo.graph_map`, the pure converter that turns the repo's module tier (grouped files, summaries, and an optional code graph) into the input format Floorplan expects. The tests use in-memory fixtures only.
- `tests/test_graph_query.py` — Unit tests for graph parsing (`repo.graph_data`) and the lookup functions in `repo.graph_query`. They run against a small hand-built graph. The `run_structure` CLI entry point in `repo.layers` is also tested.
- `tests/test_hook.py` — Tests for the post-commit staleness hook in `repo.hook`: where it gets installed, and that it never overwrites a foreign hook or hook manager. It uses real git repos (via `git` subprocesses), because `core.hooksPath`, worktrees and file-tracking state can't be faked without one.
- `tests/test_html_view.py` — Unit tests for the `repo.html_view` module, which produces browser-viewable HTML copies of Markdown files. The tests check that diagrams can be drawn, that links are rewired to the rendered pages, and that unsafe content is neutralized.
- `tests/test_index.py` — Tests for corpus construction in the semantic index (`repo.index`): which artifacts and prose files are indexed, how text is chunked, how results are capped per source, and how queries are tokenized. Each test class documents, in its docstring, the retrieval-quality problem it guards against.
- `tests/test_injection.py` — Unit tests for the `repo.injection` module, which builds the text injected into editor-assistant context files (Claude, Copilot, Cursor). They cover the freshness note wording, routing rules, how Claude and Copilot blocks differ, inlining of graph-report highlights, and advertising of `2brain structure` commands.
- `tests/test_llm_wiki_graph.py` — Pytest suite for the `llm_wiki` module (imported via `from repo import llm_wiki`). It covers parsing graphify's `graph.json` into a file set and adjacency map, mapping source paths to wiki page paths, deciding which files get documented, reading and writing page frontmatter, and classifying page freshness. `load_graph` is written defensively because graphify's key names have changed across releases, and these tests pin the shapes it must handle.
- `tests/test_memory.py` — Tests that the repo-memory store, `.2brain/repo-memory.json`, is always written by `memory.write_memory_report`. The file must exist even when there are zero entries (labelled "S1" in the module docstring). Existing entries must also survive a report write unchanged.
- `tests/test_mermaid_asset.py` — Tests for the mermaid asset cache in `repo.mermaid_asset`. They check that only bytes matching the pinned SRI hash are ever kept in the cache or installed into a repo. Tampered downloads and tampered cache files must be rejected or replaced.
- `tests/test_model_size.py` — Pytest suite for `shared.model_size`. It checks that a model's parameter count is read correctly from its name, and that small local models are flagged as "weak" and get a warning.
- `tests/test_modules.py` — Pytest suite for the `modules` tier in `scripts/repo.py`. It covers how files are grouped into modules, how file-level dependency edges are lifted to module level, how a purpose summary is extracted from a file's wiki page, how module note names are built, and how Mermaid diagrams are rendered.
- `tests/test_noninteractive.py` — Tests that the `REPO_NONINTERACTIVE` environment variable makes every interactive prompt behave as if there were no terminal. It also checks that the `reindex` and `remember` flows don't advance the graph baseline when graphify doesn't run.
- `tests/test_preflight.py` — Tests the credential preflight, which the module docstring calls "the only place that prompts", and the state-file readers in `repo.state` that fail loudly on corruption. It pins down when a target is kept, when it falls back to a local model, and when the process exits. It also checks that the state readers handle missing or corrupt files as intended.
- `tests/test_providers.py` — Pytest suite for `scripts/shared/providers.py`. It checks that LLM dispatch sends each call to the adapter named by the `LlmTarget` passed in and returns that target with the text. It also checks that a `MissingCredential` triggers a local fallback, that credential checks behave correctly per provider, and that the `claude` CLI adapter reports failures clearly.
- `tests/test_repo_cli.py` — Pytest suite for the repo CLI's supporting modules: graph gating (`repo.graphify`), state-file readers and writers (`repo.state`), layer building and reindexing (`repo.layers`), and git-status parsing. It covers the `.2brain/` directory conventions and keeps several pipeline invariants from regressing, such as pinning the graph baseline head and stamping an explicit head.
- `tests/test_scope.py` — Pytest suite for the `.2brainignore` scope filter, implemented in the `scope` module imported via `from repo import scope`. It pins down how include/exclude patterns match paths, how scope files are saved and loaded, and how CLI flags, environment variables and the on-disk file combine to produce the effective scope.
- `tests/test_semantic_query.py` — Characterization tests for `index.semantic_query` (from the `repo` package's `index` module). They pin down its behavior in four areas: input validation, scoring, query expansion, and result shape.
- `tests/test_start_page.py` — Pytest tests for the root start page generator (`repo.start_page`). They check that the page links only files that exist, escapes its output, and is a single self-contained HTML document written to the repo root.
- `tests/test_validate.py` — Tests for `repo.validate`, the checks that validate LLM-generated wiki pages, and for the correction loop in `llm_wiki` that uses them. The validator tests run on plain strings. The loop tests run `llm_wiki.generate` on a one-file temporary repo with a scripted fake LLM.
- `tests/test_wrapper_map.py` — Tests that the 2brain wrappers run every command (including the map) in the single "scripts" container. `2brain.sh` is run for real in a sandbox against a fake container engine that logs each call. `2brain.ps1` can't run in the test environment, so its text is checked for the same rules.

---
[[knowledge-hub_INDEX|← knowledge-hub index]]
