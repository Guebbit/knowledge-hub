---
source: tests/conftest.py
source_sha256: 27cf8b6bf4a3a9257cf2dfc9dd423c989d88a5d83ab2938a52fdfec58cd2a593
context_sha256: 1db6f1e92515af6467e76d17917651897685b578d8c480dda6db78731674b2a0
generated_at: 2026-12-09T00:14:59.575930+00:00
model: claude-code:claude-sonnet-5-5
---

# tests/conftest.py

## Purpose
Shared pytest fixtures for the test suite. Its module docstring states that the suite deliberately covers only pure logic: how files are grouped into modules, how the scope filter decides what is documented, and how graphify's JSON is parsed. These parts decide what the expensive LLM layers are asked to do, so a bug there is most likely and most costly. They can be tested without a network or a running model.

## Key elements
- `repo(tmp_path)`: a pytest fixture that returns the path of pytest's temporary directory as a `str`. It gives tests an empty repository directory for scope/cache round-trips.

## Relationships
None. The file has no imports beyond `pytest`, and no graph neighbors. Test modules in the suite get the `repo` fixture through pytest's normal `conftest.py` discovery.

## Notes
- The fixture returns a `str`, not a `pathlib.Path`, so code under test receives a plain string path.
- The directory starts empty. Each test that uses `repo` has to create any files it needs.
