"""
The start page: one HTML file in the repo root that links the human-read 2brain files.

Why a file in the root: `.2brain/` is a folder you have to know about. A single
`2BRAIN.html` is visible in the file manager, opens with a double-click, and holds
the shortcuts to everything a person reads.

Markdown targets are linked through their browser copy (repo/html_view.py), because a
browser shows raw `.md` as text and never draws the diagrams.

Links are relative, so the page keeps working when the repo is moved. Only files
that exist get a link; the page is rewritten after every layer, so it grows as
layers are built. It has no script and no network use: HTML and CSS in one file.
"""

from __future__ import annotations

import html
from dataclasses import dataclass
from pathlib import Path

from repo import html_view
from shared import config

# Name of the page, written in the repo root.
START_PAGE_NAME = "2BRAIN.html"


@dataclass(frozen=True)
class Shortcut:
    """One link on the page: where it goes and what a person finds there."""

    title: str
    path: str
    hint: str


# Inline stylesheet. System colours follow the viewer's light or dark theme.
_CSS = """
:root { color-scheme: light dark; --bg: #fafafa; --card: #fff; --ink: #1c1c1e; --dim: #6b6b70; --line: #dcdce0; --accent: #3b5bdb; }
@media (prefers-color-scheme: dark) {
  :root { --bg: #17171a; --card: #202024; --ink: #ececf0; --dim: #9a9aa2; --line: #34343a; --accent: #8da2fb; }
}
* { box-sizing: border-box; }
body { margin: 0; padding: 2rem 1rem; background: var(--bg); color: var(--ink); font: 16px/1.5 system-ui, sans-serif; }
main { max-width: 44rem; margin: 0 auto; }
h1 { margin: 0 0 .25rem; font-size: 1.6rem; }
p.sub { margin: 0 0 1.5rem; color: var(--dim); }
ul { list-style: none; margin: 0; padding: 0; display: grid; gap: .6rem; }
a { display: block; padding: .8rem 1rem; background: var(--card); border: 1px solid var(--line); border-radius: .6rem; color: inherit; text-decoration: none; }
a:hover, a:focus-visible { border-color: var(--accent); outline: none; }
a strong { display: block; color: var(--accent); }
a span { color: var(--dim); font-size: .92rem; }
footer { margin-top: 1.5rem; color: var(--dim); font-size: .85rem; }
code { font-family: ui-monospace, monospace; }
"""


def _view(source_rel: str) -> str:
    """Path of the browser copy of a Markdown file; empty stays empty (not found)."""
    return html_view.view_path(source_rel) if source_rel else ""


def _candidates(repo: Path) -> list[Shortcut]:
    """Every shortcut the page could show, in reading order, whether or not it exists yet."""
    out = config.OUT_DIR
    # The module index is named after the repo, so find it instead of rebuilding the name.
    module_indexes = sorted((repo / config.MODULES_DIR).glob("*_INDEX.md"))
    module_index = module_indexes[0].relative_to(repo).as_posix() if module_indexes else ""
    return [
        Shortcut("Visual map", f"{config.MAP_DIR}/index.html", "The app as boxes. Double-click a box to go inside."),
        Shortcut("Overview", _view(f"{config.LLM_WIKI_DIR}/OVERVIEW.md"), "What this repo is, for a first-time reader."),
        Shortcut("Module map", _view(module_index), "One note per folder, with a diagram."),
        Shortcut("Architecture", _view(f"{config.ARCH_DIR}/overview.md"), "How the parts talk to each other."),
        Shortcut("How to run it", _view(f"{out}/EXECUTION.md"), "Build, run and test commands taken from the repo."),
        Shortcut("Graph report", _view(f"{config.GRAPHIFY_OUT}/GRAPH_REPORT.md"), "The graph in words: hubs and communities."),
    ]


def existing_shortcuts(repo: Path) -> list[Shortcut]:
    """The shortcuts whose target is a real file right now."""
    return [s for s in _candidates(repo) if s.path and (repo / s.path).is_file()]


def _item(shortcut: Shortcut) -> str:
    """One list entry. Text is escaped; the path is URL-safe because it is repo-relative."""
    href = html.escape(shortcut.path, quote=True)
    return (
        f'<li><a href="{href}"><strong>{html.escape(shortcut.title)}</strong>'
        f"<span>{html.escape(shortcut.hint)}</span></a></li>"
    )


def render_start_page(repo_name: str, shortcuts: list[Shortcut]) -> str:
    """Pure: the whole HTML document for these shortcuts."""
    items = "\n".join(_item(s) for s in shortcuts)
    body = items or "<li><span>Nothing built yet. Run <code>2brain &lt;repo&gt;</code>.</span></li>"
    title = html.escape(f"{repo_name} · 2brain")
    return (
        "<!doctype html>\n"
        f'<html lang="en"><head><meta charset="utf-8"><title>{title}</title>\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        f"<style>{_CSS}</style></head>\n"
        f"<body><main><h1>{html.escape(repo_name)}</h1>\n"
        '<p class="sub">Shortcuts to what 2brain built. Regenerated on every run.</p>\n'
        f"<ul>\n{body}\n</ul>\n"
        "<footer>Pages are browser copies of the Markdown notes; the originals are in "
        "<code>.2brain/</code> for your editor.</footer>\n"
        "</main></body></html>\n"
    )


def refresh_browser_files(repo_path: str, repo_name: str) -> Path:
    """Write the browser copies, then the start page that links them; return the page path."""
    views = html_view.write_views(repo_path)
    page = write_start_page(repo_path, repo_name)
    print(f"Start    : {page} ({len(views)} browser pages)")
    return page


def write_start_page(repo_path: str, repo_name: str) -> Path:
    """Write `<repo>/2BRAIN.html` listing what exists now; return its path."""
    repo = Path(repo_path)
    page = repo / START_PAGE_NAME
    page.write_text(render_start_page(repo_name, existing_shortcuts(repo)), encoding="utf-8")
    return page
