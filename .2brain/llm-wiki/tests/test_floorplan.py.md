---
source: tests/test_floorplan.py
source_sha256: ee4a40a1bb2d8458f1887d6bf7b08c3f6d4b867f8aeb1fb037631a767992e2bf
context_sha256: 2315a9349a4c9a3ed40bab829d5c8d0082bcdb8268e07b28e38bcffc8f6e9fa2
generated_at: 2026-12-09T00:16:38.113903+00:00
model: claude-code:claude-sonnet-5-5
---

# tests/test_floorplan.py

## Purpose
Unit tests for the floorplan module, which fetches and runs scripts from a pinned "floorplan" checkout. The tests check that the pinned commit is verified before any third-party code runs. They cover the pin format, checkout reuse, fetching, and script execution. Git and subprocess calls are monkeypatched, so no network or real git is needed.

## Key elements
- `_git_output(monkeypatch, head=, status=)`: helper that patches `floorplan.git.output` to answer `rev-parse` and `status` with canned values.
- `TestPin`:
  - `FLOORPLAN_SHA` is exactly 40 lowercase hex characters.
  - `checkout_dir(cache)` is `cache / FLOORPLAN_SHA`.
  - The configured floorplan cache directory is not under `/target-repo`.
- `TestCheckoutIsPinned`: `_checkout_is_pinned` returns `False` for a dirty checkout (`status` is non-empty) or a checkout at another commit. It returns `True` only for a clean checkout at the pin.
- `TestFetchPinned`:
  - If git ends up at a different commit, `_fetch_pinned` raises `UserError("refusing to run")` and removes the checkout directory.
  - A non-zero git exit becomes a `UserError` carrying stderr.
- `TestPinnedScripts`:
  - `pinned_scripts` re-fetches when `_checkout_is_pinned` is false.
  - When it is true, no fetch happens. The result is `<cache>/<sha>/skills/floorplan/scripts`.
- `TestRunScript`:
  - The `_capture` helper replaces `subprocess.run` as seen by the floorplan module and records its calls.
  - `run_script` runs `node <scripts>/<script> <repo> *args` with `cwd=repo` and a positive `timeout`, and returns stdout.
  - A non-zero exit raises `UserError("<script> failed:\n<output>")`.

## Relationships
- Imports `UserError` from `scripts/shared/utils.py`. It is the expected failure type in the fetch and run tests.
- The module under test (`floorplan`) is imported through `scripts/repo.py`'s package, and the tests exercise its `FLOORPLAN_SHA`, `checkout_dir`, `_checkout_is_pinned`, `_fetch_pinned`, `pinned_scripts` and `run_script`.
- `tests_test_floorplan_py_completedprocess` and `tests_test_floorplan_py_monkeypatch` are the `CompletedProcess` and pytest `monkeypatch` objects. They are used as fake git/subprocess results and to patch module attributes.

## Notes
- Tests patch attributes on the `floorplan` module (`git`, `subprocess`), so they depend on `floorplan` importing those modules by name.
- The `_fetch_pinned` fake `capture` returns `"f" * 40` for `rev-parse` and an empty string otherwise. This simulates a checkout that ends up at the wrong commit.
