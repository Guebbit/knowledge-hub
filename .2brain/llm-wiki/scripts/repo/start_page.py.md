---
source: scripts/repo/start_page.py
source_sha256: 54ca0709ff712b48ea6d31c00a6d7facdefd73733871b47d89f3065e4c700477
context_sha256: ee6b5f9ce71ef29ea0802d921b5ffafa860349071014879ab4daa843132effd8
generated_at: 2026-12-09T00:12:54.919863+00:00
model: claude-code:claude-sonnet-5-5
---

# scripts/repo/start_page.py

## Purpose
Generates `2BRAIN.html`, a single self-contained HTML start page in the repo root. It links the Markdown notes and visual map that 2brain builds. A person can double-click it in a file manager instead of knowing about `.2brain/`. It uses no script and no network. Links are relative, and only targets that exist get a link.

## Key elements
- `START_PAGE_NAME`: the page filename, `"2BRAIN.html"`.
- `Shortcut`: frozen dataclass with `title`, `path` (repo-relative) and `hint`.
- `_CSS`: inline stylesheet with light and dark themes via `prefers-color-scheme`.
- `_view(source_rel)`: maps a Markdown path to its browser copy through `html_view.view_path`. An empty input returns an empty string.
- `_candidates(repo)`: lists every possible shortcut in reading order. The shortcuts are Visual map, Overview, Module map, Architecture, How to run it and Graph report. The module index is found by globbing `*_INDEX.md` in the modules directory. Directory names come from `shared.config`.
- `existing_shortcuts(repo)`: keeps only shortcuts whose target is a real file.
- `_item(shortcut)`: renders one `<li><a>` entry with HTML-escaped text.
- `render_start_page(repo_name, shortcuts)`: a pure function that returns the full HTML document. With no shortcuts it shows a "Nothing built yet" message.
- `write_start_page(repo_path, repo_name)`: writes the page to `<repo>/2BRAIN.html` and returns its path.
- `refresh_browser_files(repo_path, repo_name)`: calls `html_view.write_views` to write the browser copies, then `write_start_page`. It prints a `Start :` line with the page count and returns the page path.

## Relationships
- `scripts/repo.py`, `scripts_repo_start_page_py_path` and `tests/test_start_page.py` are graph neighbors. The file content doesn't show how any of them uses this module or how it uses them.

## Notes
- The page is rewritten after every layer, so it grows as layers are built.
- `render_start_page` is pure and `write_start_page` does the I/O. This makes rendering easy to test without touching the filesystem.
- The Visual map link points directly at `<MAP_DIR>/index.html`. It is not routed through `_view`, because it is already HTML.
