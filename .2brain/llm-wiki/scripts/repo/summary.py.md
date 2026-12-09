---
source: scripts/repo/summary.py
source_sha256: ae6c8872c3be255e71879f1f4e9525f955e0986c5e0114e41d4df7ff277d1360
context_sha256: 23826d70a5e6bf122b0d3ab004a25f14824c2391a02a9a4e206cd6314da9c1da
generated_at: 2026-12-09T00:13:19.507109+00:00
model: claude-code:claude-sonnet-5-5
---

# scripts/repo/summary.py

## Purpose
Collects labelled lines while the three run layers execute and prints them once as a closing summary block. Without it, the only way to see what happened in a full run is to scroll back through hundreds of progress lines.

## Key elements
- `_SUMMARY`: module-level list of `(label, value)` tuples, kept in call order. It is cleared after printing.
- `_RUN_START`: `time.monotonic()` value captured when the module is imported. The "Elapsed" line is measured from it.
- `record(label, value)`: appends a labelled line to the summary.
- `print_summary(title)`: prints the summary, then clears it.
  - Does nothing if no lines were recorded.
  - Appends an `Elapsed` line, formatted with `format_duration`.
  - Left-aligns labels to the widest label.
  - Wraps the title and lines between horizontal rules (`─`). The rule is at least as wide as the longest line or the title plus 2.

## Relationships
- Imports `format_duration` from `scripts/shared/progress.py` to render the elapsed time.
- Its neighbors `scripts/repo.py` and `scripts/repo/commands.py` sit in the same dependency graph. The file itself only shows that it exposes `record` and `print_summary` for callers to use.

## Notes
- State is global and per process. Because `print_summary` clears the list, a second call prints nothing unless new lines were recorded.
- "Elapsed" is measured from module import, not from the start of the first layer.
- The `Elapsed` line is added by `print_summary` itself, so callers should not record it.
