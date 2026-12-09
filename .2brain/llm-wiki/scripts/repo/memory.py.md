---
source: scripts/repo/memory.py
source_sha256: 73a66153c3e82fa2fb1480bc0ae3e4b2345c36f068a936acc10a0cd5f37bb6ce
context_sha256: 7ba2400628223d10847ce96a2a0129ab1707bd918cdfe9aad461cc57cfb1d170
generated_at: 2026-12-09T00:11:28.944946+00:00
model: claude-code:claude-sonnet-5-5
---

# scripts/repo/memory.py

## Purpose
Durable, repository-scoped memory storage for 2brain. Entries are persisted to `<OUT_DIR>/repo-memory.json` inside the target repo and mirrored to a markdown report (`<OUT_DIR>/REPO_MEMORY.md`, written into the target repo's output directory) for human inspection.

## Key elements
- `load_entries(repo_path)`: Reads the JSON store and returns validated, normalized entry dicts. Returns `[]` if the file is missing. Raises `ValueError` on invalid JSON or a non-list `entries` field. Non-dict entries, or entries missing any of the string fields `id`, `text`, `kind`, `source` or `created_at`, are silently skipped. `head` and `index_revision` default to `""`.
- `add_entry(repo_path, *, text, kind, source, head, index_revision)`: Adds an entry or updates an existing one.
  - `kind` is lowercased and must be `fact`, `decision` or `runbook`.
  - Duplicates are matched on `(kind, casefolded text)`. A duplicate gets its `source`, `head` and `index_revision` refreshed and keeps its original `created_at`.
  - A new entry's `id` is the first 16 hex characters of `sha256("kind:text")`.
  - An empty `source` becomes `"manual"`.
- `sync_entries(repo_path, *, head, index_revision)`: Stamps all entries with the current git head and index revision. Writes only if something changed and returns the number of entries updated.
- `write_memory_report(repo_path)`: Renders the markdown report and returns its path. Each entry shows its kind, text, id, source and created_at. It also creates `repo-memory.json` if it is missing, even with zero entries.
- `memory_digest(repo_path)`: Returns a SHA-256 over `id|kind|text` for every entry, for index revisioning. It ignores `source`, `head` and timestamps.
- Private helpers: `_memory_file`, `_memory_report_file`, `_normalize_text` (collapses whitespace and rejects empty text) and `_write_entries` (writes `{version: 1, updated_at, entries}`).

## Relationships
- `scripts/shared/utils.py`: provides `now_iso()`, used for `created_at` and the store's `updated_at`.
- The module also imports `config` from the `shared` package for `OUT_DIR`, which determines where the JSON and markdown files are written. That file is not among the listed graph neighbors.
- The other listed neighbor, `scripts_repo_memory_py_path`, has no visible interaction in this file.

## Notes
- Every function takes `repo_path` as a string and re-reads the file from disk. There is no caching or locking.
- `load_entries` re-normalizes text on read, but it does not validate `kind`.
- The `write_memory_report` docstring says the state file's `layers.memory.artifact` always points at `repo-memory.json`. That is why the function guarantees the file exists. The state file itself is not handled in this module.
