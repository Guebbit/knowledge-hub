"""Browser copies of Markdown: diagrams drawable, links rewired, nothing unsafe."""

from __future__ import annotations

from pathlib import Path

from repo import html_view
from repo.html_view import render_markdown, render_page, view_path, write_views

_PAGES = {".2brain/arch/overview.md", ".2brain/arch/Other.md"}
_SRC = ".2brain/arch/overview.md"


class TestRenderMarkdown:
    """Block and inline conversion."""

    def test_mermaid_fence_becomes_drawable_block(self) -> None:
        out = render_markdown("```mermaid\ngraph LR\n  A --> B\n```", _SRC, _PAGES)
        assert '<pre class="mermaid">graph LR\n  A --&gt; B</pre>' in out

    def test_other_fence_is_plain_code(self) -> None:
        assert "<pre><code>x &lt; y</code></pre>" in render_markdown("```\nx < y\n```", _SRC, _PAGES)

    def test_frontmatter_is_dropped(self) -> None:
        assert "tags" not in render_markdown("---\ntags: a\n---\n\n# T", _SRC, _PAGES)

    def test_table_and_nested_list(self) -> None:
        table = render_markdown("| a | b |\n|---|---|\n| 1 | 2 |", _SRC, _PAGES)
        assert "<th>a</th>" in table and "<td>2</td>" in table
        nested = render_markdown("- one\n  - two", _SRC, _PAGES)
        assert nested.count("<ul>") == 2

    def test_html_in_text_is_escaped(self) -> None:
        assert "<script>" not in render_markdown("hi <script>x</script>", _SRC, _PAGES)

    def test_inline_marks_and_code_untouched(self) -> None:
        out = render_markdown("**b** and *i* and `**no**`", _SRC, _PAGES)
        assert "<strong>b</strong>" in out and "<em>i</em>" in out and "<code>**no**</code>" in out


class TestLinks:
    """Links to rendered pages are rewired; others never dangle."""

    def test_md_link_to_rendered_page_becomes_html(self) -> None:
        assert 'href="Other.html"' in render_markdown("[x](./Other.md)", _SRC, _PAGES)

    def test_link_to_unrendered_page_is_plain_text(self) -> None:
        out = render_markdown("[x](./Missing.md)", _SRC, _PAGES)
        assert "href" not in out and "x" in out

    def test_web_link_stays(self) -> None:
        assert 'href="https://a.b"' in render_markdown("[x](https://a.b)", _SRC, _PAGES)

    def test_bracketed_label_link_is_a_link(self) -> None:
        out = render_markdown("[[Expand]](./Other.md)", _SRC, _PAGES)
        assert 'href="Other.html">Expand' in out and "(./" not in out

    def test_wikilink_resolves_sibling(self) -> None:
        assert 'href="Other.html">lbl' in render_markdown("[[Other|lbl]]", _SRC, _PAGES)


class TestPage:
    """The document shell."""

    def test_mermaid_loads_local_first_then_pinned_online(self) -> None:
        page = render_page("", "t", "../../../2BRAIN.html")
        assert 'src="../../../.2brain/map/mermaid.min.js"' in page
        assert "mermaid@11.4.1" in page and "sha384-" in page and "strict" in page

    def test_view_path_mirrors_layout(self) -> None:
        assert view_path(".2brain/arch/overview.md") == ".2brain/view/arch/overview.html"


class TestWriteViews:
    """Files on disk."""

    def test_writes_and_prunes(self, tmp_path: Path) -> None:
        (tmp_path / ".2brain/arch").mkdir(parents=True)
        (tmp_path / ".2brain/arch/a.md").write_text("# A", encoding="utf-8")
        stale = tmp_path / ".2brain/view/arch/gone.html"
        stale.parent.mkdir(parents=True)
        stale.write_text("old", encoding="utf-8")
        written = write_views(str(tmp_path))
        assert written == [".2brain/view/arch/a.html"]
        assert not stale.exists()
        assert 'href="../../../2BRAIN.html"' in (tmp_path / written[0]).read_text(encoding="utf-8")
        assert html_view.VIEW_DIR == ".2brain/view"
