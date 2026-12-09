---
source: scripts/repo/index.py
source_sha256: 0a9064a3ca4ae7232265bcddb883f0fc0ccac914f5d1eb3a1296832bb4523ea9
context_sha256: 5f2b29f2f80e5717b02d107c1a3695ed266f5160a7ac9acb6f4396f87d015c9f
generated_at: 2026-12-09T00:09:59.041987+00:00
model: claude-code:claude-sonnet-5-5
---

# scripts/repo/index.py

## Purpose
Builds and serves a lightweight TF-IDF semantic index over 2brain's generated artifacts and durable repo memory. The index is stored as `repo-index.json` under `OUT_DIR`. `2brain query` uses it to retrieve passages by cosine similarity.

## Key elements
- **`_index_file(repo)`**: returns the path to `<repo>/<OUT_DIR>/repo-index.json`.
- **Corpus allowlist** (`_ALLOWLISTED_ARTIFACT_FILES`, `_ALLOWLISTED_MD_DIRS`): only three top-level generated reports (the execution, repo-memory and repo-context markdown files under `OUT_DIR`), the llm-wiki directory and the arch directory are indexed. `_REQUIRED_ARTIFACTS` lists the execution and repo-memory reports.
- **`_artifact_files(repo)`**: collects the allowlisted artifact files plus `*.md` under the allowlisted directories. It skips stale llm-wiki pages.
- **`_is_stale_prose_page(repo, page)`**: true for a leftover llm-wiki page whose source file is now prose and is indexed directly. It uses `is_prose` from the llm-wiki module.
- **`_source_prose_files(repo)`**: finds in-scope prose sources (README, docs and similar) to index as themselves. Candidates come from `graph.json` via the llm-wiki module's `load_graph`, filtered by the scope module's `load`. It returns `[]` if no graph exists. The visible code is cut off partway through the final filter.
- **`_tokenize` / `_stem`**: lowercase regex tokens (`[a-z0-9]{2,}`), a stop-word filter, then a light one-suffix stemmer. The stemmer handles `ies/ing/es/ed/s`, undoes consonant doubling after `ing`/`ed`, and rejects stems shorter than 3 characters.
- **`_chunk_plain_text`**: splits text into chunks of at most 1200 characters. A blank line ends a chunk only once it has at least 120 characters, so headings attach to the section they introduce. `_append_trailing_block` folds a short final scrap into the previous chunk.
- **`_hash_text` / `_load_text`**: a SHA-256 helper and a UTF-8 reader that replaces invalid bytes.
- **Ranking constants**:
  - `_TITLE_WEIGHT = 3` (title terms are repeated to raise their weight).
  - Query expansion: `_QUERY_EXPANSION_TERMS`, the 0.65/0.35 base/expanded score weights, `_EXPANSION_SEED_TERMS_PER_CHUNK`, and `_EXPANSION_CONFIDENCE_RATIO = 1.2`.
  - `_MAX_CHUNKS_PER_SOURCE = 1`.

The imports (`Counter`, `json`, `math`, `now_iso`) indicate that index building, scoring and query functions follow in the rest of the file. They are not visible here.

## Relationships
- **`scripts/shared/utils.py`**: supplies `now_iso`, imported here.
- **`counter`**: the `Counter` class from `collections`, imported, presumably for term-frequency counting.
- **`scripts/repo.py`**: a neighbor in the graph. The shown portion does not show how it interacts with this file.
- **`scripts_repo_index_py_path`**: a neighbor in the graph. The shown portion does not show how it interacts with this file.
- The file also imports the llm-wiki, memory and scope modules from the `repo` package and `config` from `shared`. These are used for the corpus decisions and output paths described above. How the memory module is used isn't visible in the shown portion.

## Notes
- The corpus is deliberately narrow. `modules/` is excluded because it duplicates the llm-wiki pages and would depress IDF. The graph report is excluded because it matches almost any query but answers none. Any new artifact tier has to be added to the allowlist explicitly.
- Prose sources are indexed as themselves, so query results point to files the caller can open.
- The stale-page check closes a window where the graph layer rebuilds the index before the wiki layer prunes old pages.
- Query expansion only applies when the top hit is at least 1.2× the runner-up, so a wrong leader can't reinforce itself.
- Capping results at one chunk per source keeps a single long document from filling the result set or the expansion seed.
