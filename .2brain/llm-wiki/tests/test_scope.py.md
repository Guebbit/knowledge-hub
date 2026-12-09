---
source: tests/test_scope.py
generated_at: 2026-12-09T00:20:42.814420+00:00
model: claude-code:claude-sonnet-5-5
---

# tests/test_scope.py

## Purpose
Pytest suite for the `.2brainignore` scope filter, implemented in the `scope` module imported via `from repo import scope`. It pins down how include/exclude patterns match paths, how scope files are saved and loaded, and how CLI flags, environment variables and the on-disk file combine to produce the effective scope.

## Key elements
- **`TestMatches`** covers `Scope.matches(path)`.
  - An empty scope matches everything.
  - `include` restricts matching to the listed paths.
  - `exclude` removes paths from the set.
  - Exclude wins over include.
  - A parametrized test checks gitignore-style semantics. `tests/**` is anchored at the root, so it excludes `tests/unit/a.ts` but not `src/tests/a.ts`. `**/tests/**` matches at any depth. `*.md` matches at any depth, including a nested `README.md` such as `docs/README.md` in the test's sample paths.
- **`TestRoundTrip`** covers `scope.save`, `scope.load` and `scope.scope_file`.
  - Both the `[include]` and `[exclude]` sections survive a save/load round trip.
  - A missing file loads as empty (`is_empty`).
  - Comments and blank lines are ignored.
  - Patterns that appear before any section header are ignored, so they can't silently become includes.
- **`TestResolve`** covers `scope.resolve(repo, cli_include=, cli_exclude=, interactive=)`.
  - A one-sided flag preserves the other side. This is a regression test: `--exclude` alone used to wipe the include list on disk.
  - An empty-string flag (`cli_include=""`) deliberately clears that side.
  - CLI flags are persisted to disk.
  - The `REPO_EXCLUDE` env var overrides the file's value but is not written back.
  - On a non-interactive first run with no file, the result is an empty scope and no file is created.
  - `_split_patterns` accepts commas and/or whitespace as separators and drops empty entries (`"a, b"`, `"a b"`, `" a ,, b "` and `"a,b"` all give `("a", "b")`).

## Relationships
- Imports `scope` from the `repo` module (`scripts/repo.py`). The tests exercise `Scope`, `load`, `save`, `scope_file`, `resolve` and `_split_patterns`.
- Relies on a `repo` pytest fixture, not defined in this file, that provides the repository directory passed to `save`, `load` and `resolve`.

## Notes
- The tests don't call `resolve` interactively. The "no file left behind" test ensures a later interactive run still gets prompted.
- `_split_patterns` is a private function that is tested directly.
- Scope fields are tuples. Equality checks compare against tuples such as `("docs/**",)`.
