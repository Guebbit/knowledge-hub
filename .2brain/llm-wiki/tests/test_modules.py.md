---
source: tests/test_modules.py
source_sha256: 8c1f81275b5d67ff270c7fa43f9963709d67b0d9723f4c258585603aa5778aec
context_sha256: a4090773c177cac454494df13c42eea0180cfa89953bc36967cce4d5b7e645d9
generated_at: 2026-12-09T00:19:35.968345+00:00
model: claude-code:claude-sonnet-5-5
---

# tests/test_modules.py

## Purpose
Pytest suite for the `modules` tier in `scripts/repo.py`. It covers how files are grouped into modules, how file-level dependency edges are lifted to module level, how a purpose summary is extracted from a file's wiki page, how module note names are built, and how Mermaid diagrams are rendered.

## Key elements
- `_files(spec)`: helper that builds a file list from `{directory: count}`. An empty-string key means the repo root.
- `TestSelectModules`: tests `modules.select_modules`.
  - Empty input gives `{}`.
  - Every file lands in exactly one module.
  - A small repo collapses to the root module `""`.
  - A subtree under `_MAX_FILES_PER_MODULE` is not split further.
  - A large tree splits into its children, and the split parent keeps its loose files.
  - The result is capped at `_MAX_MODULES` without losing files.
  - A flat oversized directory is never split.
  - Members are sorted.
- `TestModuleAdjacency`: tests `modules.module_adjacency`.
  - File edges are lifted to module edges.
  - Intra-module edges are dropped.
  - Edges to files outside the grouping are ignored.
  - The result is symmetric.
- `TestFilePurpose`: tests `modules.file_purpose`.
  - It extracts the `## Purpose` paragraph.
  - It falls back to the first prose when the section is missing.
  - It returns `""` for an empty page.
  - It strips headings and bullet markers.
- `TestNaming`: tests `modules.page_name_for` and `modules._mermaid_id`.
  - Note names are namespaced by repo.
  - They never collide with per-file page names from `llm_wiki.page_path_for`.
  - The root module is named `<repo>_ROOT.md`.
  - Mermaid IDs are safe identifiers.
- `TestMermaid`: tests `_mermaid_overview` and `_mermaid_local`.
  - The overview renders one node per module and one undirected edge (`---`) per pair.
  - Edges are capped at `_MAX_DIAGRAM_EDGES`, with a "hidden to keep the diagram readable" note.
  - An isolated module gets an empty local diagram.
- `TestFoldColocatedTests` (M2): tests `_directory_of`.
  - Nested `tests/`, `test/` and `__tests__/` directories fold into their parent directory.
  - A top-level tests tree is unaffected.
  - Co-located tests end up in the same module as their code, and that module is not a test tree.
- `TestTestTreesMergeFirst` (M1): tests `_is_test_tree`, and checks that when the module count exceeds the cap, test trees merge away before domain modules. The scenario is 27 domain modules plus a large `tests/` tree.
- `TestRootEdgesDroppedFromDiagrams` (M3): the root module keeps its node and its note, but its edges are omitted from the overview diagram and from other modules' local diagrams. The visible tests also check that the root's own local diagram still shows its links.

## Relationships
- Imports `modules` from `repo`, the neighbor `scripts/repo.py`. The tests call the `modules` API and private helpers directly: `select_modules`, `module_adjacency`, `file_purpose`, `page_name_for`, `_directory_of`, `_is_test_tree`, `_mermaid_*`, `_MAX_FILES_PER_MODULE`, `_MAX_MODULES`, `_MAX_DIAGRAM_EDGES` and `_ROOT_MODULE`.
- One naming test also imports `llm_wiki` from `repo`, to check that module note names don't collide with per-file page names.

## Notes
- The tests depend on private names (underscore-prefixed helpers and constants), so renaming them breaks the tests.
- Thresholds are referenced through the module constants rather than hard-coded. Some tests use fixed counts, such as 27 domain modules, which assume the current `_MAX_MODULES`.
- The `M1`, `M2` and `M3` labels in the class docstrings name specific grouping and diagram rules.
