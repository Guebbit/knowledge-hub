---
source: tests/test_start_page.py
source_sha256: 4b173faf9a8a1e8aafbeea79f4d2d1953f57c569bb342c7c29c32c05a9364ab4
context_sha256: 16223142344d385842f8646b9078e01fe94a1a1dcd02f4c1e2127e7413019c03
generated_at: 2026-12-09T00:21:11.937649+00:00
model: claude-code:claude-sonnet-5-5
---

# tests/test_start_page.py

## Purpose
Pytest tests for the root start page generator (`repo.start_page`). They check that the page links only files that exist, escapes its output, and is a single self-contained HTML document written to the repo root.

## Key elements
- `_touch(repo, rel)`: helper that creates a file containing `"x"`, along with its parent folders.
- `TestExistingShortcuts`:
  - An empty repo returns `[]` from `existing_shortcuts`.
  - With `.2brain/map/index.html`, `.2brain/view/modules/demo_INDEX.html` and a sibling `.md` file in `.2brain/modules/` present, only the two `.html` paths are returned, in that order. The `.md` file is not offered.
- `TestRender`:
  - `render_start_page("demo", [Shortcut(...)])` emits a relative `href=".2brain/map/index.html"`.
  - The output contains no `<script` and no `http`.
  - A name such as `<b>x</b>` is HTML-escaped.
  - With no shortcuts, the page contains "Nothing built yet".
- `TestWrite`:
  - `write_start_page(str(tmp_path), "demo")` returns `tmp_path / start_page.START_PAGE_NAME`. The page links `.2brain/view/EXECUTION.html` when that file exists.
  - `refresh_browser_files(str(tmp_path), "demo")` first builds `.2brain/view/EXECUTION.html` from a Markdown source in `.2brain/`. It then returns the written page, which links that file.

## Relationships
- Tests `scripts/repo/start_page.py` and imports `start_page`, `Shortcut`, `existing_shortcuts`, `render_start_page` and `write_start_page` from it. It also uses `START_PAGE_NAME` and `refresh_browser_files`.
- The `from repo import ...` import resolves to the `repo` package under `scripts/`, which is also where `scripts/repo.py` sits. This file does not show how `scripts/` gets onto the import path.

## Notes
- Every test uses pytest's `tmp_path`, so no real repository is touched. The `.2brain/...` files the tests create exist only inside that temporary directory.
- The "no `http`" assertion means the rendered page can't contain any `http` text, not only external links.
- `refresh_browser_files` is expected to create the `.2brain/view/*.html` copies from Markdown sources before the start page is written. The test shows this only for `EXECUTION`.
