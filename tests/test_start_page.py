"""The root start page: only existing files are linked, output is escaped and self-contained."""

from __future__ import annotations

from pathlib import Path

from repo import start_page
from repo.start_page import Shortcut, existing_shortcuts, render_start_page, write_start_page


def _touch(repo: Path, rel: str) -> None:
    """Create an empty file, with its folders."""
    path = repo / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("x", encoding="utf-8")


class TestExistingShortcuts:
    """Only targets that exist are offered."""

    def test_empty_repo_has_none(self, tmp_path: Path) -> None:
        assert existing_shortcuts(tmp_path) == []

    def test_lists_what_exists_and_finds_the_module_index(self, tmp_path: Path) -> None:
        _touch(tmp_path, ".2brain/map/index.html")
        _touch(tmp_path, ".2brain/view/modules/demo_INDEX.html")
        _touch(tmp_path, ".2brain/modules/demo_INDEX.md")
        paths = [s.path for s in existing_shortcuts(tmp_path)]
        assert paths == [".2brain/map/index.html", ".2brain/view/modules/demo_INDEX.html"]


class TestRender:
    """The document is one file with no script and no external links."""

    def test_links_are_relative_and_self_contained(self) -> None:
        page = render_start_page("demo", [Shortcut("Map", ".2brain/map/index.html", "boxes")])
        assert 'href=".2brain/map/index.html"' in page
        assert "<script" not in page
        assert "http" not in page

    def test_escapes_names(self) -> None:
        page = render_start_page("<b>x</b>", [])
        assert "<b>x</b>" not in page
        assert "Nothing built yet" in page


class TestWrite:
    """The file lands in the repo root."""

    def test_writes_root_file(self, tmp_path: Path) -> None:
        _touch(tmp_path, ".2brain/view/EXECUTION.html")
        page = write_start_page(str(tmp_path), "demo")
        assert page == tmp_path / start_page.START_PAGE_NAME
        assert ".2brain/view/EXECUTION.html" in page.read_text(encoding="utf-8")

    def test_refresh_builds_browser_copies_first(self, tmp_path: Path) -> None:
        _touch(tmp_path, ".2brain/EXECUTION.md")
        page = start_page.refresh_browser_files(str(tmp_path), "demo")
        assert (tmp_path / ".2brain/view/EXECUTION.html").is_file()
        assert ".2brain/view/EXECUTION.html" in page.read_text(encoding="utf-8")
