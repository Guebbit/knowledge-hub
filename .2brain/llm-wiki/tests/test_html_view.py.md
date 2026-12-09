---
source: tests/test_html_view.py
generated_at: 2026-12-09T00:18:07.987370+00:00
model: claude-code:claude-sonnet-5-5
---

# tests/test_html_view.py

## Purpose
Unit tests for the `repo.html_view` module, which produces browser-viewable HTML copies of Markdown files. The tests check that diagrams can be drawn, that links are rewired to the rendered pages, and that unsafe content is neutralized.

## Key elements
- `_PAGES` / `_SRC`: shared fixtures. `_PAGES` is the set of Markdown page paths that count as rendered. `_SRC` is the source page path used as the link base.
- `TestRenderMarkdown`: tests `render_markdown` block and inline conversion.
  - A `mermaid` fence becomes `<pre class="mermaid">` with escaped content.
  - Other fences become escaped `<pre><code>`.
  - Frontmatter is dropped.
  - Tables render `<th>`/`<td>`, and nested lists render nested `<ul>`.
  - Raw HTML such as `<script>` is escaped.
  - `**bold**` and `*italic*` become `<strong>` and `<em>`, while inline code is left untouched.
- `TestLinks`: link handling.
  - `.md` links to rendered pages become `.html`.
  - Links to pages that aren't in the rendered set become plain text with no `href`.
  - Web links are kept.
  - A link whose label is bracketed, such as `[[Expand]](path.md)`, is treated as a normal link.
  - `[[Other|lbl]]` wikilinks resolve to a sibling page.
- `TestPage`: tests `render_page` and `view_path`.
  - `render_page` loads Mermaid from the local `.2brain/map/mermaid.min.js` first. It falls back to a pinned `mermaid@11.4.1` with a `sha384-` integrity hash and `strict` security level.
  - `view_path` mirrors the source layout, mapping a path under `.2brain/` to the matching path under `.2brain/view/` with an `.html` extension.
- `TestWriteViews`: tests `write_views` against a `tmp_path` directory.
  - It returns the list of written relative paths.
  - It deletes stale `.html` files that have no source.
  - The generated page links back to `2BRAIN.html` via a relative `href`.
  - `html_view.VIEW_DIR` equals `.2brain/view`.

## Relationships
- Imports `html_view` and the functions `render_markdown`, `render_page`, `view_path` and `write_views` from `repo.html_view`. That module is in `scripts/repo/html_view.py` and is the code under test.
- `scripts/repo.py` is a graph neighbor. The test only imports through the `repo` package name, and the file content doesn't show how the two relate.

## Notes
- The tests assume that `repo` is importable, so `scripts` must be on the Python path.
- The "unrendered page" test relies on `_PAGES` membership: a link target absent from that set is de-linked rather than left dangling.
