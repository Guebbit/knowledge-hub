---
source: tests/test_config.py
source_sha256: a8224fbd7676834f3e6d837bdf36fbe413090f82e981d187035edc2f4434cbaa
context_sha256: 1db6f1e92515af6467e76d17917651897685b578d8c480dda6db78731674b2a0
generated_at: 2026-12-09T00:15:54.738944+00:00
model: claude-code:claude-sonnet-5-5
---

# tests/test_config.py

## Purpose
Unit tests for the generated-path bookkeeping in `shared.config`. They check that files a 2brain run writes itself count as "generated" (so they don't register as source changes), while the scope file does not, because editing it is a real reason to re-run the wiki.

## Key elements
- `TestGeneratedFiles` is the single test class, and it checks membership in `config.GENERATED_FILES`.
  - `test_gitignore_is_generated` asserts `.gitignore` is in `GENERATED_FILES`.
  - `test_scope_file_is_not_generated` asserts `config.SCOPE_FILE` is not in `GENERATED_FILES`. Its docstring gives the reason: a `.2brainignore` edit should trigger a wiki re-run.
  - `test_existing_managed_files_are_still_generated` asserts that `CLAUDE.md`, `.graphifyignore`, `.gitattributes` and one more managed path under `.github/` are all in `GENERATED_FILES`. It guards against regressions for these previously managed files.

## Relationships
It imports only `config` from the `shared` package and reads two of its names, `GENERATED_FILES` and `SCOPE_FILE`. It has no other dependencies and no graph neighbors.

## Notes
- The module docstring refers to this behavior as "S2". The file doesn't define what that label means.
- The tests only check set membership. They don't exercise any logic that consumes `GENERATED_FILES`.
