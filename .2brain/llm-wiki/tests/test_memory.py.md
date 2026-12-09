---
source: tests/test_memory.py
generated_at: 2026-12-09T00:18:58.753150+00:00
model: claude-code:claude-sonnet-5-5
---

# tests/test_memory.py

## Purpose
Tests that the repo-memory store, `.2brain/repo-memory.json`, is always written by `memory.write_memory_report`. The file must exist even when there are zero entries (labelled "S1" in the module docstring). Existing entries must also survive a report write unchanged.

## Key elements
- `TestWriteMemoryReportEnsuresTheJsonFile` is the only test class.
  - `test_empty_memory_still_creates_repo_memory_json` calls `write_memory_report(repo)` on a fresh repo. It then asserts that `.2brain/repo-memory.json` exists and that its `"entries"` list is `[]`.
  - `test_existing_entries_are_left_untouched` adds one entry with `memory.add_entry(...)`, using `kind="runbook"`, `source="manual"`, `head="abc123"` and `index_revision="rev1"`. It records the file text, calls `write_memory_report`, and asserts the file text is byte-for-byte identical.

## Relationships
- It imports `memory` from the `repo` package, which is the neighbor `scripts/repo.py` area. The tests exercise `memory.write_memory_report` and `memory.add_entry` through that import.
- It uses a `repo` fixture that is not defined in this file. The fixture presumably lives in a shared conftest and supplies a repo path. The tests wrap it in `Path(repo)`.

## Notes
- The store path is `<repo>/.2brain/repo-memory.json`, and the JSON has a top-level `"entries"` key.
- The second test compares raw text, so `write_memory_report` must not rewrite or reformat the file when entries exist.
