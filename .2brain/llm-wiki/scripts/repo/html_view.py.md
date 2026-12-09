---
source: scripts/repo/html_view.py
source_sha256: ed927da5b6f768c2119a9b43a83a4d1dcd5eb361d391e65c1d8920776f775606
context_sha256: b6fb04599262efc010915a30a30d0a8c5da12769910d9d19b9683f78a09a3c63
generated_at: 2026-12-09T00:09:40.524115+00:00
model: claude-code:claude-sonnet-5-5
---

# scripts/repo/html_view.py

## Purpose
Writes browser-viewable `.html` twins of the human-read Markdown pages (overview, module notes, architecture, execution, graph report) under `<OUT_DIR>/view/`, mirroring the folder layout so relative links keep working. Browsers show `.md` as plain text, so Mermaid diagrams would otherwise appear as code. Per-file wiki pages are machine-oriented and are not copied.

## Key elements
- `VIEW_DIR`: `<config.OUT_DIR>/view`, the output folder for the HTML copies.
- `_CSS`: inline stylesheet shared by all pages, with light and dark mode via `prefers-color-scheme`.
- `source_pages(repo)`: sorted repo-relative paths of the Markdown files that get a copy. These are the execution page, the wiki overview, the graph report, and the `*.md` files in the modules and architecture dirs. Only files that exist are included.
- `view_path(source_rel)`: maps a source `.md` path to its `.html` path under `VIEW_DIR`.
- `render_markdown(text, source_rel, pages)`: pure converter from Markdown to an HTML body. It drops frontmatter and is built on `_block`, a block dispatcher.
  - Handles headings, fenced code, pipe tables, nested lists, blockquotes and paragraphs.
  - The helpers are `_collect`, `_is_plain`, `_table`, `_list` and `_fence`.
  - Mermaid fences become `<pre class="mermaid">`.
- `_inline`: escapes text, then applies code spans, bold, italic, links and wikilinks. Code spans are parked behind placeholders so they aren't marked up again.
- `_link`, `_wikilink`, `_resolve`, `_href`: rewrite links. Web and `#` links are kept as they are. Relative `.md` links to rendered pages become relative `.html` links. Other targets become plain label text. `[[note|label]]` links to a sibling module note.
- `render_page(body, title, back_href)`: pure function that wraps a body in a full HTML document. It adds a "← all shortcuts" nav link and the Mermaid loader scripts.
- `_LOADER`, `_local_src`: try the local Mermaid copy first and fall back to the pinned online copy on error. The online script carries an SRI hash and `crossOrigin='anonymous'`.
- `write_views(repo_path)`: the entry point that writes the views and returns `list[str]`. Its body is cut off in the source I was given, so I can't describe it further.

## Relationships
- `scripts/repo/mermaid_asset.py`: supplies `LOCAL_MERMAID`, `MERMAID_SRI` and `MERMAID_URL`, which the page loader uses.
- `tests/test_html_view.py`: the test file for this module.
- `scripts_repo_html_view_py_match` and `scripts_repo_html_view_py_path`: graph nodes tied to this file. I can't tell more from the content.

## Notes
- No script of ours runs in the page. Mermaid is the only script, with `securityLevel: 'strict'`, and the pinned URL is integrity-checked. Offline, diagrams stay readable as text.
- The renderer is a small hand-rolled Markdown subset, not a full parser. Inline patterns run in a fixed order on escaped text, and `[[label]](url)` is treated as a plain link rather than a wikilink.
- `_local_src` assumes `back_href` ends in `2BRAIN.html`. It strips that suffix to find the Mermaid path.
