"""
Browser copies of the human-read Markdown files, so Mermaid diagrams actually draw.

A browser shows `.md` as plain text, which turns every architecture diagram into
code. This module writes an `.html` twin of each human-read page under
`<OUT_DIR>/view/`, in the same folder layout, so relative links keep working.

Only pages a person reads are copied (overview, module notes, architecture,
execution, graph report). Per-file wiki pages are for machines and stay as `.md`.

Safety: no script of ours runs in the page. The only script is Mermaid, pinned to
one exact version with an integrity hash, so a changed file is refused by the
browser. Offline, the diagram simply stays readable as text.
"""

from __future__ import annotations

import html
import os
import re
from collections.abc import Callable
from pathlib import Path, PurePosixPath

from repo.mermaid_asset import LOCAL_MERMAID, MERMAID_SRI, MERMAID_URL
from shared import config

# Folder, inside the repo, that holds the browser copies.
VIEW_DIR = f"{config.OUT_DIR}/view"

# Inline stylesheet shared by every page. System colours follow light or dark mode.
_CSS = """
:root { color-scheme: light dark; --bg: #fafafa; --card: #fff; --ink: #1c1c1e; --dim: #6b6b70; --line: #dcdce0; --accent: #3b5bdb; }
@media (prefers-color-scheme: dark) {
  :root { --bg: #17171a; --card: #202024; --ink: #ececf0; --dim: #9a9aa2; --line: #34343a; --accent: #8da2fb; }
}
* { box-sizing: border-box; }
body { margin: 0; padding: 1.5rem 1rem 3rem; background: var(--bg); color: var(--ink); font: 16px/1.6 system-ui, sans-serif; }
main { max-width: 52rem; margin: 0 auto; }
nav { margin-bottom: 1rem; font-size: .9rem; }
a { color: var(--accent); }
h1, h2, h3, h4 { line-height: 1.25; margin: 1.6em 0 .5em; }
pre { overflow-x: auto; padding: .8rem; background: var(--card); border: 1px solid var(--line); border-radius: .5rem; }
pre.mermaid { background: transparent; border: 0; text-align: center; }
code { font-family: ui-monospace, monospace; font-size: .92em; }
:not(pre) > code { background: var(--card); border: 1px solid var(--line); border-radius: .3rem; padding: 0 .3rem; }
table { border-collapse: collapse; display: block; overflow-x: auto; }
th, td { border: 1px solid var(--line); padding: .35rem .6rem; text-align: left; vertical-align: top; }
th { background: var(--card); }
blockquote { margin: 1em 0; padding-left: 1rem; border-left: 3px solid var(--line); color: var(--dim); }
"""

# Matches a `---` frontmatter block at the very top of a file.
_FRONTMATTER = re.compile(r"\A---\n.*?\n---\n", re.DOTALL)

# Inline patterns, applied to already-escaped text, in this order.
_CODE_SPAN = re.compile(r"`([^`]+)`")
_BOLD = re.compile(r"\*\*(.+?)\*\*")
_ITALIC = re.compile(r"(?<![\w*])\*([^*\s][^*]*?)\*(?![\w*])")
_LINK = re.compile(r"\[([^\]]+)\]\(([^)\s]+)\)")
_BRACKETED_LINK = re.compile(r"\[\[([^\]]+)\]\]\(([^)\s]+)\)")
_WIKILINK = re.compile(r"\[\[([^\]|]+)(?:\|([^\]]+))?\]\]")

# Block patterns.
_HEADING = re.compile(r"^(#{1,6})\s+(.*)$")
_LIST_ITEM = re.compile(r"^(\s*)(?:[-*+]|\d+\.)\s+(.*)$")
_TABLE_RULE = re.compile(r"^\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?$")


def source_pages(repo: Path) -> list[str]:
    """Repo-relative paths of the Markdown files worth a browser copy, sorted."""
    out = repo / config.OUT_DIR
    found = [out / "EXECUTION.md", out / "llm-wiki" / "OVERVIEW.md", repo / config.GRAPHIFY_OUT / "GRAPH_REPORT.md"]
    found += sorted((repo / config.MODULES_DIR).glob("*.md"))
    found += sorted((repo / config.ARCH_DIR).glob("*.md"))
    return [p.relative_to(repo).as_posix() for p in found if p.is_file()]


def view_path(source_rel: str) -> str:
    """Repo-relative path of the browser copy of a repo-relative Markdown file."""
    inside = PurePosixPath(source_rel).relative_to(config.OUT_DIR)
    return f"{VIEW_DIR}/{inside.with_suffix('.html').as_posix()}"


def _resolve(source_rel: str, target: str, pages: set[str]) -> str | None:
    """The repo-relative page a relative `.md` link points to, if we render it."""
    base = PurePosixPath(source_rel).parent
    resolved = os.path.normpath((base / target.split("#")[0]).as_posix())
    return resolved if resolved in pages else None


def _href(source_rel: str, target_rel: str) -> str:
    """Relative URL from one browser copy to another."""
    start = PurePosixPath(view_path(source_rel)).parent.as_posix()
    return os.path.relpath(view_path(target_rel), start)


def _inline(text: str, source_rel: str, pages: set[str]) -> str:
    """Escape one line of text and apply code, bold, italic and link markup."""
    spans: list[str] = []

    def keep_code(match: re.Match[str]) -> str:
        """Park code spans so their content is not marked up again."""
        spans.append(f"<code>{match.group(1)}</code>")
        return f"\x00{len(spans) - 1}\x00"

    out = _CODE_SPAN.sub(keep_code, html.escape(text, quote=False))
    # `[[Expand]](./x.md)` is a plain link with brackets in its label, not a wikilink.
    out = _BRACKETED_LINK.sub(r"[\1](\2)", out)
    out = _WIKILINK.sub(lambda m: _wikilink(m, source_rel, pages), out)
    out = _LINK.sub(lambda m: _link(m, source_rel, pages), out)
    out = _ITALIC.sub(r"<em>\1</em>", _BOLD.sub(r"<strong>\1</strong>", out))
    return re.sub(r"\x00(\d+)\x00", lambda m: spans[int(m.group(1))], out)


def _wikilink(match: re.Match[str], source_rel: str, pages: set[str]) -> str:
    """`[[note|label]]` → link to the sibling module note, or just the label."""
    name, label = match.group(1), match.group(2) or match.group(1)
    target = _resolve(source_rel, f"{name}.md", pages)
    return f'<a href="{_href(source_rel, target)}">{label}</a>' if target else label


def _link(match: re.Match[str], source_rel: str, pages: set[str]) -> str:
    """`[text](url)`: web links stay, rendered `.md` targets become `.html`, others become text."""
    label, url = match.group(1), match.group(2)
    if re.match(r"[a-z][a-z0-9+.-]*:", url) or url.startswith("#"):
        return f'<a href="{url}">{label}</a>'
    target = _resolve(source_rel, url, pages)
    return f'<a href="{_href(source_rel, target)}">{label}</a>' if target else label


def _table(rows: list[str], source_rel: str, pages: set[str]) -> str:
    """Turn pipe-table lines (header, rule, body) into an HTML table."""

    def cells(line: str) -> list[str]:
        """Split one table row into its trimmed cells."""
        return [c.strip() for c in line.strip().strip("|").split("|")]

    def row(line: str, tag: str) -> str:
        """One `<tr>` of header or data cells."""
        inner = "".join(f"<{tag}>{_inline(c, source_rel, pages)}</{tag}>" for c in cells(line))
        return f"<tr>{inner}</tr>"

    body = "".join(row(r, "td") for r in rows[2:])
    return f"<table><thead>{row(rows[0], 'th')}</thead><tbody>{body}</tbody></table>"


def _list(lines: list[str], source_rel: str, pages: set[str]) -> str:
    """A list block as nested `<ul>`; nesting follows indentation, ordered or not."""
    out: list[str] = []
    depths: list[int] = []
    for line in lines:
        match = _LIST_ITEM.match(line)
        indent, text = len(match.group(1)), match.group(2)
        while depths and indent < depths[-1]:
            depths.pop()
            out.append("</ul>")
        if not depths or indent > depths[-1]:
            depths.append(indent)
            out.append("<ul>")
        out.append(f"<li>{_inline(text, source_rel, pages)}</li>")
    out.extend("</ul>" for _ in depths)
    return "".join(out)


def _fence(lang: str, code: list[str]) -> str:
    """A fenced block: Mermaid gets a drawable block, anything else a plain `<pre>`."""
    body = html.escape("\n".join(code), quote=False)
    if lang == "mermaid":
        return f'<pre class="mermaid">{body}</pre>'
    return f"<pre><code>{body}</code></pre>"


def _collect(lines: list[str], start: int, belongs: Callable[[str], bool]) -> int:
    """Index just past the run of lines, from `start`, for which `belongs(line)` holds."""
    end = start
    while end < len(lines) and belongs(lines[end]):
        end += 1
    return end


def _is_plain(line: str) -> bool:
    """A line that continues a paragraph (not blank, not another block's start)."""
    return bool(line.strip()) and not (
        line.startswith(("```", "|")) or _HEADING.match(line) or _LIST_ITEM.match(line)
    )


def render_markdown(text: str, source_rel: str, pages: set[str]) -> str:
    """Pure: Markdown (frontmatter dropped) → HTML body for the page at `source_rel`."""
    lines = _FRONTMATTER.sub("", text).split("\n")
    out: list[str] = []
    i = 0
    while i < len(lines):
        i = _block(lines, i, out, source_rel, pages)
    return "\n".join(out)


def _block(lines: list[str], i: int, out: list[str], source_rel: str, pages: set[str]) -> int:
    """Render the one block that starts at line `i`; return the index after it."""
    line = lines[i]
    if line.startswith("```"):
        end = _collect(lines, i + 1, lambda ln: not ln.startswith("```"))
        out.append(_fence(line[3:].strip(), lines[i + 1:end]))
        return end + 1
    heading = _HEADING.match(line)
    if heading:
        level = len(heading.group(1))
        out.append(f"<h{level}>{_inline(heading.group(2), source_rel, pages)}</h{level}>")
        return i + 1
    if line.startswith("|") and i + 1 < len(lines) and _TABLE_RULE.match(lines[i + 1].strip()):
        end = _collect(lines, i, lambda ln: ln.startswith("|"))
        out.append(_table(lines[i:end], source_rel, pages))
        return end
    if _LIST_ITEM.match(line):
        end = _collect(lines, i, lambda ln: bool(_LIST_ITEM.match(ln)))
        out.append(_list(lines[i:end], source_rel, pages))
        return end
    if line.startswith(">"):
        end = _collect(lines, i, lambda ln: ln.startswith(">"))
        quote = " ".join(ln.lstrip("> ") for ln in lines[i:end])
        out.append(f"<blockquote>{_inline(quote, source_rel, pages)}</blockquote>")
        return end
    if not line.strip():
        return i + 1
    end = _collect(lines, i, _is_plain)
    out.append(f"<p>{_inline(' '.join(lines[i:max(end, i + 1)]), source_rel, pages)}</p>")
    return max(end, i + 1)


# Draws the diagrams once Mermaid is there; loadOnline is the fallback when the local file is absent.
_LOADER = (
    "function drawDiagrams(){if(window.mermaid){mermaid.initialize({startOnLoad:false,securityLevel:'strict'});"
    "mermaid.run();}}"
    "function loadOnline(){var s=document.createElement('script');"
    f"s.src='{MERMAID_URL}';s.integrity='{MERMAID_SRI}';s.crossOrigin='anonymous';"
    "s.onload=drawDiagrams;document.head.appendChild(s);}"
)


def _local_src(back_href: str) -> str:
    """Relative URL of the local Mermaid copy, from a page whose way back to the root is `back_href`."""
    return html.escape(back_href.removesuffix("2BRAIN.html") + LOCAL_MERMAID, quote=True)


def render_page(body: str, title: str, back_href: str) -> str:
    """Pure: the full HTML document around a rendered body."""
    return (
        "<!doctype html>\n"
        f'<html lang="en"><head><meta charset="utf-8"><title>{html.escape(title)}</title>\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        f"<style>{_CSS}</style></head>\n"
        f'<body><main><nav><a href="{html.escape(back_href, quote=True)}">← all shortcuts</a></nav>\n'
        f"{body}\n</main>\n"
        # Mermaid is loaded from the local copy; if that file is missing, from the pinned online one.
        # https://mermaid.js.org/config/usage.html (securityLevel 'strict' keeps its sanitiser on)
        f"<script>{_LOADER}</script>\n"
        f'<script src="{_local_src(back_href)}" onload="drawDiagrams()" onerror="loadOnline()"></script>\n'
        "</body></html>\n"
    )


def _title(source_rel: str) -> str:
    """Tab title for a page: its file name without folder or extension."""
    return PurePosixPath(source_rel).stem.replace("_", " ")


def write_views(repo_path: str) -> list[str]:
    """Write the browser copy of every human-read page; return their repo-relative paths."""
    repo = Path(repo_path)
    sources = source_pages(repo)
    pages = set(sources)
    written: list[str] = []
    for source_rel in sources:
        target_rel = view_path(source_rel)
        target = repo / target_rel
        target.parent.mkdir(parents=True, exist_ok=True)
        body = render_markdown((repo / source_rel).read_text(encoding="utf-8"), source_rel, pages)
        back = os.path.relpath("2BRAIN.html", PurePosixPath(target_rel).parent.as_posix())
        target.write_text(render_page(body, _title(source_rel), back), encoding="utf-8")
        written.append(target_rel)
    _prune(repo, set(written))
    return written


def _prune(repo: Path, keep: set[str]) -> None:
    """Delete browser copies whose Markdown source no longer exists."""
    for old in (repo / VIEW_DIR).rglob("*.html"):
        if old.relative_to(repo).as_posix() not in keep:
            old.unlink()
