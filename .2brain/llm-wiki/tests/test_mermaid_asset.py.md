---
source: tests/test_mermaid_asset.py
source_sha256: 40fea959ac1d4a66b30b8cde4daa34fb395740c8cf57b05ce69304a9092e7868
context_sha256: b0820497e6d23393ffb01eef43ed40184c0ef3a7aad245bc80ddf155e3b1152c
generated_at: 2026-12-09T00:19:11.022131+00:00
model: claude-code:claude-sonnet-5-5
---

# tests/test_mermaid_asset.py

## Purpose
Tests for the mermaid asset cache in `repo.mermaid_asset`. They check that only bytes matching the pinned SRI hash are ever kept in the cache or installed into a repo. Tampered downloads and tampered cache files must be rejected or replaced.

## Key elements
- `_pin(monkeypatch, payload)`: patches `mermaid_asset.MERMAID_SRI` to `mermaid_asset._sri(payload)`, so `payload` becomes the pinned file.
- `_serve(monkeypatch, payload)`: patches `urlopen` on the `urllib.request` module that `mermaid_asset` references with a fake returning `payload` as a `BytesIO`. It returns the list of requested URLs.
- `TestFetch` covers `fetch_mermaid(cache_dir)`:
  - A download matching the pin is kept and returned.
  - A wrong hash raises `UserError` and leaves nothing at `cached_path(...)`.
  - A verified cache means no second network call (exactly one URL is requested across two fetches).
  - A tampered cached file (`b"evil"`) is replaced with the good bytes.
- `TestInstall` covers `install_mermaid(cache_dir, repo_dir)`:
  - The verified file is copied to `repo/<LOCAL_MERMAID>`.
  - A tampered download raises `UserError` and installs nothing.

## Relationships
- Imports `mermaid_asset` from `repo` (`scripts/repo.py`). It uses `fetch_mermaid`, `install_mermaid`, `cached_path`, `LOCAL_MERMAID`, `MERMAID_SRI`, and `_sri`.
- Imports `UserError` from `scripts/shared/utils.py`. It is the exception expected on hash mismatch.
- Uses pytest's `monkeypatch` and `tmp_path` fixtures, with `Path` for filesystem handling. The network and the pin are replaced entirely, so no real requests are made.

## Notes
- The fake's signature is `fake_open(url, timeout)`, so the code under test must pass `timeout` in a compatible way.
- `_pin` and `_serve` patch module attributes, so changes to how `mermaid_asset` stores its pin or opens URLs will break these tests.
