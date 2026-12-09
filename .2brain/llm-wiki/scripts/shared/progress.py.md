---
source: scripts/shared/progress.py
source_sha256: d1fede68bd9edf46f069d943f9be3a28c14a331b426de443e5e84c5619644e4f
context_sha256: 177543fd5a734b54049336aa12d90096ffa34e8d0c0adec302f69c5471d48e3d
generated_at: 2026-12-09T00:14:22.216990+00:00
model: claude-code:claude-sonnet-5-5
---

# scripts/shared/progress.py

## Purpose
Progress reporting for the long, LLM-backed layers (wiki and module runs). Those runs are sequences of model calls that each take seconds to minutes, so a per-step counter with elapsed time and an ETA lets users tell a working run from a hung one. It covers calls the project makes itself, where the total and the duration of finished steps are known. The docstring contrasts this with graphify, which gets a heartbeat in `repo.py`.

## Key elements
- `format_duration(seconds)`: renders a duration as `45s`, `4m12s` or `1h04m`. It truncates to whole seconds and clamps negatives to 0.
- `Progress(total, label)`: tracks steps through a job of known length.
  - `label` is left-justified to a fixed width of 9 (`_LABEL_WIDTH`).
  - `done` is the number of completed steps.
  - `elapsed` is a property that returns seconds since construction, measured with `time.monotonic()`.
  - `step(detail)` increments `done` and prints a flushed line: `label: [done/total] detail · elapsed · ~ETA left`. The `done` counter is padded to the width of `total`.
  - `summary()` returns a string like `3/10 in 1m05s`.
  - `_eta()` returns the ETA suffix. It is empty before the first step and once `done >= total`.

## Relationships
The neighbors `scripts/repo/arch.py`, `llm_wiki.py`, `modules.py` and `summary.py` are the LLM-backed layers this file's docstring describes. They are its consumers, and this file imports nothing from them. This page only shows what the docstring says, not how each neighbor calls it.

## Notes
- The ETA is a running mean (`elapsed / done * remaining`), not a trend model. The docstring says per-item cost varies with file size but has no trend.
- The clock starts when `Progress` is constructed, not at the first `step`. Time spent before the first step therefore counts toward `elapsed` and the ETA.
- `step()` is called after a step completes, so it records finished work and does not announce work about to start.
- Output goes through `print` to stdout with `flush=True`. There is no logging integration.
