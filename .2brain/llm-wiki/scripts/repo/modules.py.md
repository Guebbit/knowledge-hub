---
source: scripts/repo/modules.py
generated_at: 2026-12-09T00:11:59.322316+00:00
model: claude-code:claude-sonnet-5-5
---

# scripts/repo/modules.py

## Purpose
Builds the human-facing "module tier" of the 2brain wiki. It writes one Markdown note per meaningful directory (about 20–30 for a large repo, not about 900), plus an INDEX hub note. The notes are linked along real dependency-graph edges and written to `<repo>/<OUT_DIR>/modules/`. This is the only documentation tier mirrored into the Obsidian vault. The per-file llm-wiki pages stay machine-facing.

## Key elements
- **`modules_dir(repo_path)`** returns the output directory (`config.MODULES_DIR` under the repo).
- **`page_name_for(module, repo_name)`** returns the note filename, e.g. `<repo>_src_auth.md`. The root module becomes `<repo>_ROOT.md`.
- **`index_name_for(repo_name)`** returns the hub filename `<repo>_INDEX.md`.
- **`module_title(module)`** returns the display title, with `/` as the suffix and "/ (repository root)" for the root.
- **`select_modules(files)`** groups file paths into modules. It does this in three steps:
  - `_directory_of` folds nested `tests/`, `test/` and `__tests__/` directories into their parent (rule M2).
  - `_split_into_modules` splits top-down by subtree size, using `_MAX_FILES_PER_MODULE = 40`.
  - `_merge_to_limit` merges the smallest modules upward until there are at most `_MAX_MODULES = 30`.
- **`_next_merge`** picks the next module to promote. Top-level test trees merge first (M1). Merges that stay inside the test tier go before ones that escape to a non-test parent. After that, smaller modules go first, then name order.
- **`_assign`** assigns each file to its longest selected directory prefix.
- **`_subtree_index`** computes file counts per subtree and the child-directory map.
- **`_MODULE_PROMPT` / `_INDEX_PROMPT`** are the LLM prompts for module notes and the index intro.
- **Tuning constants:** `_MAX_FILES_IN_PROMPT`, `_MAX_LINKS_IN_NOTE`, and `_MAX_DIAGRAM_EDGES = 70` (the edge budget for the INDEX diagram).
- **`.modules-cache.json`** is the cache file name (`_cache_file`). A content hash over each module's member pages keeps re-runs free when nothing changed.

The visible part of the file ends partway through `_assign`. The code that calls the LLM, writes notes and builds the index is not shown here.

## Relationships
- **`scripts/repo/vault.py`** provides `mirror_layer`, `prune_markdown` and `repo_display_name`. These are imported here to mirror the module notes into the vault and prune stale ones.
- **`scripts/shared/providers.py`** provides `LlmTarget` and `call_llm`, used to generate the module and index prose.
- **`scripts/shared/progress.py`** provides `Progress`, used for progress reporting.
- **`scripts/shared/utils.py`** provides `now_iso`.
- **`scripts/repo/commands.py`** is a graph neighbor. It is presumably the caller that triggers module generation, but that isn't visible in the shown content.
- **`shared.config`** supplies `MODULES_DIR`.
- **Per-file wiki pages** are the input. Module notes are written from their summaries, not from source.

## Notes
- **Cost:** it takes about 25 LLM calls instead of about 900, because notes are summarized from existing per-file pages.
- **Filename uniqueness:** filenames are prefixed with the repo name. Obsidian resolves `[[...]]` links by filename across the whole shared vault, so two repos with the same `src/ui/` would otherwise collide.
- **Name history:** this tier used to live at `<OUT_DIR>/wiki/`. It was renamed to `modules/` because the old name was one token from `llm-wiki/` and implied the opposite audience.
- **No collision with per-file pages:** those always end in the source file's extension, so they can't match a module note name.
- **Merge termination:** `_merge_to_limit` stops if a merge pass doesn't change the module set. A promotion doesn't always reduce the count, and this check prevents an infinite loop.
- **Root module:** it is represented by the empty string (`_ROOT_MODULE = ""`).
