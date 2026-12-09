---
source: scripts/shared/utils.py
source_sha256: 61e89984fb292bc311c60d5f8b7d4a967c8a59bdcd3484af170127692fee0e67
context_sha256: a2fa58a4e1a5289750692555460248388be1c39024abee7651b3e705f5b2f9cf
generated_at: 2026-12-09T00:14:54.693854+00:00
model: claude-code:claude-sonnet-5-5
---

# scripts/shared/utils.py

## Purpose
Tiny shared helpers used across all modules, kept in one place so there is a single copy to change. It provides an error type for user-facing failures, a CLI exit helper, a UTC timestamp function, and a filename slugifier.

## Key elements
- `UserError(Exception)`: a failure to report to the user as a message, not a bug to trace. Library code raises it (or a subclass) instead of calling `die()`, which keeps that code testable and reusable. Only CLI entry points turn it into an exit.
- `die(msg) -> NoReturn`: prints `ERROR: <msg>` to stderr and calls `sys.exit(1)`. The `NoReturn` annotation tells type checkers that code after a `die()` call is unreachable.
- `now_iso() -> str`: returns the current UTC time as an ISO-8601 string (`datetime.now(UTC).isoformat()`).
- `slugify(text) -> str`: lowercases and strips the text, deletes characters that are not word characters, whitespace, or hyphens, and collapses runs of whitespace, underscores, and hyphens into a single hyphen. It truncates the result to 60 characters. Example: `"How to fix GPU OOM!"` becomes `"how-to-fix-gpu-oom"`.

## Relationships
The graph lists these modules as neighbors: `scripts/main.py`, `scripts/models.py`, `scripts/repo.py`, `scripts/brain/readers.py`, and the `scripts/repo/` modules `commands`, `floorplan`, `graphify`, `hook`, `index`, `layers`, `llm_wiki`, `map_command`, `memory` and `mermaid_asset`. These are consumers of the helpers here. The file's own imports are only the standard library (`re`, `sys`, `datetime`, `typing`). The `noreturn` neighbor corresponds to the `NoReturn` type that `die()` uses in its return annotation.

## Notes
- `die()` is meant for CLI entry points. Library code should raise `UserError` so callers can decide how to handle it.
- `slugify` truncates at 60 characters after normalizing. The result can end in a hyphen if the cut lands on one, and an input with no word characters gives an empty string.
