---
source: tests/test_index.py
source_sha256: 5ecb5c9953201c3857439723372a0f9b02a22fb228d4275ca5baca8b49ad4ceb
context_sha256: 4946bf79e66228cbc50f1308e87f5058220fda8ffd4c77a988dbe61c9e1bb50f
generated_at: 2026-12-09T00:18:22.042212+00:00
model: claude-code:claude-sonnet-5-5
---

# tests/test_index.py

## Purpose
Tests for corpus construction in the semantic index (`repo.index`): which artifacts and prose files are indexed, how text is chunked, how results are capped per source, and how queries are tokenized. Each test class documents, in its docstring, the retrieval-quality problem it guards against.

## Key elements
- `_touch(path, text)`: helper that creates parent directories and writes a file.
- `_write_graph(repo, files)`: helper that writes a minimal `.2brain/graphify-out/graph.json` with nodes carrying `source_file`.
- `TestArtifactFiles`: checks `index._artifact_files`.
  - It indexes pages under `llm-wiki/` and `arch/`, plus the top-level report files in `.2brain/` when present.
  - It excludes the `modules/` directory tier, the graph report under `graphify-out/`, raw graph dumps and caches, `repo-index.json` and `.2brain-state.json`.
- `TestPerSourceCap`: checks `index._cap_per_source`.
  - It keeps one result per source and keeps the best (first) chunk.
  - It never pads up to the limit.
  - It accepts a custom `source_of` for nested `{chunk, base_score}` records.
- `TestProseSourcesAreIndexedDirectly`: checks `index._source_prose_files`.
  - It collects in-scope prose (README, docs) from the graph and excludes code.
  - `.2brainignore` scope rules still apply.
  - A missing graph returns `[]`.
  - Prose chunks carry the real source path with kind `"source"`.
- `TestStaleProsePagesAreNotDoubleIndexed`: a leftover wiki page that summarizes a prose file under `llm-wiki/docs/` is excluded, but the overview page in `llm-wiki/` is kept.
- `TestChunkingDoesNotStrandHeadings`: checks `index._chunk_plain_text`.
  - Headings merge into the section they introduce.
  - A trailing scrap merges into the previous chunk.
  - Substantial paragraphs still split.
  - A tiny document still yields one chunk.
- `TestWikiPageChunks`: checks `index._build_chunk_records`.
  - A wiki page's frontmatter `source:` replaces the page path, with kind `"wiki"`.
  - Frontmatter never reaches the indexed text.
  - Headerless artifacts, such as the top-level execution report, name themselves by their path under `.2brain/` with kind `"artifact"`.
- `TestTokenizeStopWordsAndStemming`: checks `index._tokenize`. Stop words are dropped, and "run/runs/running" and "test/testing" share stems. The visible content ends partway through this class.

## Relationships
- `scripts/repo.py`: the test file imports `index` from `repo` (`from repo import index`) and exercises its private functions `_artifact_files`, `_cap_per_source`, `_source_prose_files`, `_build_chunk_records`, `_chunk_plain_text` and `_tokenize`.
- The `repo` fixture used by most tests is not defined in this file. It presumably comes from a shared conftest and supplies a temporary repo root.

## Notes
- The tests assert on private (underscore-prefixed) functions, so renaming them breaks the tests.
- Most assertions encode retrieval-quality rationale, such as avoiding double-indexing (which depresses IDF) and not letting one document dominate results. Read the class docstrings before changing the behavior they cover.
