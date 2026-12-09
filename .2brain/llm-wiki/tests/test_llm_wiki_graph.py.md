---
source: tests/test_llm_wiki_graph.py
source_sha256: 2130d2a4a7b433194ca613691aeeb2c76ec66b231d62653454f062c073ae7f01
context_sha256: a4090773c177cac454494df13c42eea0180cfa89953bc36967cce4d5b7e645d9
generated_at: 2026-12-09T00:18:50.675202+00:00
model: claude-code:claude-sonnet-5-5
---

# tests/test_llm_wiki_graph.py

## Purpose
Pytest suite for the `llm_wiki` module (imported via `from repo import llm_wiki`). It covers parsing graphify's `graph.json` into a file set and adjacency map, mapping source paths to wiki page paths, deciding which files get documented, reading and writing page frontmatter, and classifying page freshness. `load_graph` is written defensively because graphify's key names have changed across releases, and these tests pin the shapes it must handle.

## Key elements
- `_write_graph(repo, payload)`: helper that writes JSON to `<repo>/<config.GRAPHIFY_OUT>/graph.json`.
- `TestLoadGraph`: tests `llm_wiki.load_graph(repo)`, which returns `(files, adjacency)`.
  - A missing or corrupt graph returns `(set(), {})` and does not raise.
  - Symbol-level nodes resolve to their `source_file`.
  - Edge endpoint keys `source/target`, `from/to` and `src/dst` are all accepted.
  - Edge containers `edges`, `links` and `relations` are all accepted.
  - Intra-file self-edges are dropped.
  - A leading `./` is stripped.
  - Adjacency is undirected.
- `TestPagePathMapping`: `page_path_for(rel)` appends `.md` to the source path. This mirrors the source tree, is invertible, and keeps paths distinct that collided under the old `_`-flattening scheme.
- `TestEmptyFilesAreNotDocumented`: `is_documentable` rejects zero-byte, whitespace-only and binary files. It accepts any file with real content, even one line, because there is no size floor. It still accepts a file with 5000 leading blank lines followed by content.
- `TestProseIsNotSummarized`: `is_prose` matches `.md`, `.txt` and `.rst` suffixes, case-insensitively. Prose files stay documentable. `read_pages` returns the raw source for prose files and the generated page from `llm_wiki_dir(repo)` for code files.
- `TestFrontmatter`: covers `render_frontmatter` and `split_frontmatter`, plus `page_frontmatter` on a missing file.
  - The fields are `source`, `source_sha256`, `context_sha256`, `generated_at` and `model`.
  - Values may contain colons, for example `ollama:qwen3:8b`.
  - Empty fields are omitted.
  - A body that begins with a `---` rule, an unknown key, or an unterminated block is not treated as frontmatter, and the text is returned whole.
- `TestClassifyPage`: `classify_page(stored, source_sha, context_sha)` returns a `PageState`. The values are `MISSING`, `FRESH`, `STALE_SOURCE` and `STALE_CONTEXT`. A page with no stored context hash counts as `STALE_CONTEXT`.

## Relationships
- `scripts/repo.py`: the test imports `llm_wiki` from `repo`, so this is the code under test. The `repo` import suggests `scripts/` is on the import path, but the tests do not show how that is set up.
- Tests use a `repo` fixture, which is not defined in this file, and pytest's `tmp_path`.

## Notes
- Several tests document past regressions in their docstrings. An empty `__init__.py` page outranked the real module in retrieval. A paraphrased `docs/ollama.md` page displaced the original. Frontmatter replaced the old `.llm-wiki-cache.json` sidecar.
- Page freshness comes from the page's own frontmatter hashes, not from a separate cache.
- `GRAPHIFY_OUT` comes from `shared.config`, which the file imports.
