---
source: tests/test_semantic_query.py
source_sha256: 2823accda0cf8c161e6c1f9a92099884c49983e840c3cf2509ec0e3958cb8f99
context_sha256: 399d4397313cde5bb1b34d592ecf3a8793c1939c76c151e7f1779abebf36fbab
generated_at: 2026-12-09T00:20:53.883440+00:00
model: claude-code:claude-sonnet-5-5
---

# tests/test_semantic_query.py

## Purpose
Characterization tests for `index.semantic_query` (from the `repo` package's `index` module). They pin down its behavior in four areas: input validation, scoring, query expansion, and result shape.

## Key elements
- `_build(repo, docs)`: test helper. It writes an execution doc (about running unit tests with pytest) plus the supplied docs into `<repo>/<config.OUT_DIR>/`. It then calls `index.build_index` with stub runtime metadata.
- `indexed` fixture: builds an index in `tmp_path` with a memory doc about deploying with docker compose to staging. It returns the repo path as a string.
- `TestValidate`:
  - Blank or whitespace queries raise `ValueError` matching "empty".
  - A missing index raises `FileNotFoundError`.
  - An index file whose `chunks` is not a valid list raises `ValueError` matching "idf/chunks".
- `TestScoreAndShape`:
  - Each result has exactly the keys `score`, `base_score`, `kind`, `source` and `text`.
  - A matching query returns a positive score.
  - Unknown terms return `[]`.
  - Results are sorted by score, best first.
  - `top_k` limits the result count and floors at 1, so `top_k=0` still returns one result.
  - No source appears more than `index._MAX_CHUNKS_PER_SOURCE` times.
- `TestExpansion`: tests the private `index._confident_seed(scored)`. It returns `False` when the top two `base_score` values are close (0.50 vs 0.49). It returns `True` for a clear winner (0.9 vs 0.1) and for a single candidate.

## Relationships
- Imports `index` via `from repo import index`, which corresponds to `scripts/repo.py`. The tests exercise `build_index`, `semantic_query`, `_MAX_CHUNKS_PER_SOURCE` and `_confident_seed` through it.
- `tests_test_semantic_query_py_path` is listed as a graph neighbor, but the file content shows no direct interaction with it.

## Notes
- Docs must be written under the `.2brain/` directory (the indexed artifact allowlist, referenced as `config.OUT_DIR`, imported from `shared`) to be indexed.
- `TestExpansion` calls the private helper `_confident_seed` directly with hand-built dicts. It does not go through an index.
