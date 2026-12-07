"""
Module tier for 2brain — the human-facing layer between per-file pages and the
whole-architecture view.

WHY THIS EXISTS
───────────────────────────────────────────────────────────────────────────────
The per-file wiki (repo/llm_wiki.py) is written for machines: one page per source
file, hundreds of them, consumed through the semantic index and REPO_CONTEXT.md
so an AI never has to open the file itself. Mirrored into an Obsidian vault it
is unreadable — a thousand disconnected nodes that bury hand-written notes.

Every mature tool in this space solves that the same way: document *units of
meaning*, not files. DeepWiki emits a few dozen topic pages; CodeBoarding (our
arch layer) emits component pages. Obsidian practice calls the same shape a Map
of Content — hub notes that index a domain so the graph reads as hubs and spokes
instead of a hairball.

This module is that tier: one note per meaningful directory, linked to the other
modules it actually depends on (edges taken from the real dependency graph), plus
an INDEX hub linking to all of them. Roughly 20–30 notes for a large repo instead
of 900, and they are the only documentation artifacts mirrored into the vault.
Written to <repo>/<OUT_DIR>/modules/ — the human-facing counterpart to the
per-file llm-wiki tier.

THE NAME
───────────────────────────────────────────────────────────────────────────────
This tier lived at <OUT_DIR>/wiki/ between 03249e4 and the rename. That name
was one token from llm-wiki/ and pointed at the opposite audience, so a path
that kept working after the split silently changed meaning: a consumer holding
the old sense read directory notes believing they were per-file pages, with no
error anywhere to signal it. `modules/` describes the shape instead of the
relationship, and matches what the code has always called these (_ROOT_MODULE,
module_title, _MAX_FILES_PER_MODULE).

COST
───────────────────────────────────────────────────────────────────────────────
Module notes are written from the *already generated* per-file page summaries,
not from source, so a full module tier is ~25 LLM calls rather than ~900. A
content hash over each module's member pages keeps re-runs free when nothing in
the module changed.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field
from pathlib import Path

from repo.vault import mirror_layer, prune_markdown, repo_display_name
from shared import config
from shared.progress import Progress
from shared.providers import LlmTarget, call_llm
from shared.utils import now_iso

_MODULES_SUBPATH = Path(config.MODULES_DIR)
_CACHE_FILENAME = ".modules-cache.json"
_INDEX_FILENAME = "INDEX.md"
_ROOT_MODULE = ""
_ROOT_PAGE_NAME = "ROOT"
# A module's own tests belong in its note, not as a competing sibling module
# (M2) — and where a top-level tests/ tree does become its own module, it
# should merge away before any domain module loses its slot to it (M1).
_TEST_DIR_NAMES = frozenset({"tests", "test", "__tests__"})

# Splitting thresholds. A directory becomes its own module when its subtree holds
# at most _MAX_FILES_PER_MODULE files; bigger subtrees are split into their
# children. _MAX_MODULES then merges the smallest modules upward so the vault
# graph stays legible — past ~30 hubs the picture stops being readable, which is
# the whole problem this tier exists to solve.
_MAX_FILES_PER_MODULE = 40
_MAX_MODULES = 30
_MAX_FILES_IN_PROMPT = 40
_MAX_LINKS_IN_NOTE = 15
# Edge budget for the INDEX diagram. A module graph can in principle hold
# n(n-1)/2 edges (435 at 30 modules); past roughly this many the picture stops
# being a map and becomes the hairball this tier exists to avoid, so the least
# structurally interesting edges are dropped and the diagram says so.
_MAX_DIAGRAM_EDGES = 70

_MODULE_PROMPT = """You are writing one page of a codebase wiki, at the level of a module (a directory), not a single file.

Write a concise Markdown page for the module `{module}`.

Structure:
## Purpose — one short paragraph: what this module is responsible for.
## Key parts — bullet list of the most important files/areas inside it and what each contributes. Group related files rather than listing every one.
## How it connects — how this module relates to the modules listed as dependencies below. Only describe real relationships.
## Where to start — one or two files a newcomer should read first, and why.

Files in this module (with their documented purpose):
{files}

Modules this one is connected to in the dependency graph:
{links}

Rules:
- Output ONLY the Markdown page body, starting at "## Purpose". No title heading, no preamble, no code fences around the whole page.
- Be factual: describe only what the evidence below supports. Never invent behavior.
- Aim for something a newcomer reads in under a minute."""

_INDEX_PROMPT = """You are writing the landing page of a codebase wiki.

Write a short Markdown introduction (2-4 sentences, no heading) for the repository `{repo}`, orienting a first-time reader: what it appears to be, and how its modules are organized.

Modules:
{modules}

Rules:
- Output ONLY the prose. No heading, no bullet list, no preamble.
- Be factual and brief. Never invent features the module names do not support."""


def modules_dir(repo_path: str) -> Path:
    return Path(repo_path) / _MODULES_SUBPATH


def _cache_file(repo_path: str) -> Path:
    return modules_dir(repo_path) / _CACHE_FILENAME


def page_name_for(module: str, repo_name: str) -> str:
    """Return the note filename for a module path (src/auth → <repo>_src_auth.md).

    The repo name is part of the filename because the vault is shared across
    projects: without it, two repos that both have `src/ui/` produce two
    `src_ui.md` notes, and an Obsidian wikilink between them would be ambiguous —
    silently welding two project graphs together, which is exactly the mess this
    tier exists to prevent. Obsidian resolves `[[...]]` by filename across the
    whole vault, so uniqueness has to be in the name itself.

    Never collides with a per-file wiki page either: those always end in the
    file's extension (`src/auth.ts` → `src_auth_ts.md`).
    """
    leaf = _ROOT_PAGE_NAME if module == _ROOT_MODULE else module.replace("/", "_")
    return f"{repo_name}_{leaf}.md"


def index_name_for(repo_name: str) -> str:
    """Return the hub note filename for a repository (namespaced, same as modules)."""
    return f"{repo_name}_{_INDEX_FILENAME}"


def module_title(module: str) -> str:
    return "/ (repository root)" if module == _ROOT_MODULE else module + "/"


def _parent(directory: str) -> str:
    return directory.rpartition("/")[0] if "/" in directory else _ROOT_MODULE


def _directory_of(rel_path: str) -> str:
    """Directory a file counts toward for module grouping.

    A NESTED tests/, test/ or __tests__/ directory folds into its parent
    (M2): `src/modules/account/tests/unit/x.test.ts` counts toward
    `src/modules/account`, not a competing `.../tests` module of its own — a
    module's tests belong in its note. A top-level tests/ tree (no parent to
    fold into) is unaffected here; the merge-order rule handles it instead (M1).
    """
    parts = rel_path.split("/")
    for i, part in enumerate(parts[:-1]):
        if part in _TEST_DIR_NAMES and i > 0:
            return "/".join(parts[:i])
    return rel_path.rpartition("/")[0] if "/" in rel_path else _ROOT_MODULE


def _is_test_tree(module: str) -> bool:
    """True for a module rooted in a top-level tests/ directory (post-M2 fold)."""
    return bool(module) and module.split("/", 1)[0] in _TEST_DIR_NAMES


def _subtree_index(direct: dict[str, list[str]]) -> tuple[dict[str, int], dict[str, set[str]]]:
    """(file count per directory subtree, child directories per directory), both keyed by directory."""
    subtree: dict[str, int] = {}
    children: dict[str, set[str]] = {}
    for directory, members in direct.items():
        node = directory
        subtree[node] = subtree.get(node, 0) + len(members)
        while node != _ROOT_MODULE:
            parent = _parent(node)
            children.setdefault(parent, set()).add(node)
            subtree[parent] = subtree.get(parent, 0) + len(members)
            node = parent
    subtree.setdefault(_ROOT_MODULE, 0)
    return subtree, children


def _split_into_modules(direct: dict[str, list[str]]) -> set[str]:
    """Directories that become modules: the top-down split by subtree size."""
    subtree, children = _subtree_index(direct)
    selected: set[str] = set()

    def visit(directory: str) -> None:
        kids = children.get(directory, set())
        if subtree.get(directory, 0) <= _MAX_FILES_PER_MODULE or not kids:
            selected.add(directory)
            return
        for child in kids:
            visit(child)
        if direct.get(directory):
            selected.add(directory)

    visit(_ROOT_MODULE)
    return selected


def _next_merge(grouped: dict[str, list[str]]) -> str | None:
    """The module to promote into its parent next, or None when only the root is left.

    Test trees merge first, however large, so domain modules never lose their
    slot to one (M1) — is_test_tree sorts before size before name. Within the
    test tier, a merge that stays inside it (tests/support -> tests) goes before
    one that would promote a node out to a non-test parent (tests -> ROOT) —
    otherwise the smallest surviving test node keeps winning ties and escapes to
    ROOT before its siblings converge, scattering test content into the
    repo-root note instead of one place.
    """
    mergeable = [m for m in grouped if m != _ROOT_MODULE]
    if not mergeable:
        return None
    return min(
        mergeable,
        key=lambda m: (
            0 if _is_test_tree(m) else 1,
            0 if _is_test_tree(m) and _is_test_tree(_parent(m)) else 1,
            len(grouped[m]),
            m,
        ),
    )


def _merge_to_limit(files: list[str], selected: set[str], grouped: dict[str, list[str]]) -> dict[str, list[str]]:
    """Merge the smallest modules into their parent until the count is legible.

    Promoting a module to its parent does not always reduce the count on the
    step that does it (the parent can absorb the child's files while the other
    children stay separate), so bail out if a pass makes no progress rather
    than risk spinning.
    """
    while len(grouped) > _MAX_MODULES:
        smallest = _next_merge(grouped)
        if smallest is None:
            break
        selected.discard(smallest)
        selected.add(_parent(smallest))
        merged = _assign(files, selected)
        if set(merged) == set(grouped):
            break
        grouped = merged
    return grouped


def select_modules(files: list[str]) -> dict[str, list[str]]:
    """Group files into modules by directory, splitting big trees and merging small ones.

    Top-down: a directory whose whole subtree fits in _MAX_FILES_PER_MODULE
    becomes one module; anything larger is split into its children, with files
    sitting directly in the split directory kept as a module of their own.
    Nested tests/ directories fold into their parent first (_directory_of, M2),
    so a module's own tests never compete with it for a slot. The result is
    then merged upward until it fits _MAX_MODULES, top-level test trees first
    however large (M1), so domain modules are what gets merged away last.
    """
    if not files:
        return {}

    direct: dict[str, list[str]] = {}
    for rel in files:
        direct.setdefault(_directory_of(rel), []).append(rel)

    selected = _split_into_modules(direct)
    return _merge_to_limit(files, selected, _assign(files, selected))


def _assign(files: list[str], selected: set[str]) -> dict[str, list[str]]:
    """Assign every file to its longest selected directory prefix."""
    grouped: dict[str, list[str]] = {}
    for rel in files:
        node = _directory_of(rel)
        while node not in selected and node != _ROOT_MODULE:
            node = _parent(node)
        grouped.setdefault(node, []).append(rel)
    return {module: sorted(members) for module, members in grouped.items() if members}


def module_adjacency(
    grouped: dict[str, list[str]], adjacency: dict[str, set[str]]
) -> dict[str, set[str]]:
    """Lift the file-level dependency graph to module level (self-edges dropped)."""
    module_of = {rel: module for module, members in grouped.items() for rel in members}
    lifted: dict[str, set[str]] = {module: set() for module in grouped}
    for source, targets in adjacency.items():
        src_module = module_of.get(source)
        if src_module is None:
            continue
        for target in targets:
            dst_module = module_of.get(target)
            if dst_module is None or dst_module == src_module:
                continue
            lifted[src_module].add(dst_module)
            lifted[dst_module].add(src_module)
    return lifted


_PURPOSE_PATTERN = re.compile(r"^##\s*Purpose\s*$(.*?)(?=^##\s|\Z)", re.MULTILINE | re.DOTALL)


def file_purpose(page_text: str) -> str:
    """Pull the one-line purpose out of a generated per-file wiki page."""
    match = _PURPOSE_PATTERN.search(page_text)
    body = match.group(1) if match else page_text
    for line in body.strip().splitlines():
        cleaned = line.strip().lstrip("-*").strip()
        if cleaned and not cleaned.startswith("#"):
            return cleaned
    return ""


def _member_digest(members: list[str], page_texts: dict[str, str]) -> str:
    hasher = hashlib.sha256()
    for rel in members:
        hasher.update(rel.encode("utf-8"))
        hasher.update(b"\0")
        hasher.update(page_texts.get(rel, "").encode("utf-8"))
        hasher.update(b"\0")
    return hasher.hexdigest()


def _load_cache(repo_path: str) -> dict[str, dict[str, str]]:
    path = _cache_file(repo_path)
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}
    modules = data.get("modules") if isinstance(data, dict) else None
    return modules if isinstance(modules, dict) else {}


def _save_cache(repo_path: str, modules: dict[str, dict[str, str]]) -> None:
    path = _cache_file(repo_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps({"version": 1, "updated_at": now_iso(), "modules": modules}, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def _count_label(count: int, noun: str) -> str:
    return f"{count} {noun}" if count == 1 else f"{count} {noun}s"


def _mermaid_id(module: str) -> str:
    """Return a Mermaid-safe node id for a module path."""
    return "m_" + (re.sub(r"[^0-9A-Za-z]+", "_", module).strip("_") or "root")


def _edge_pairs(linked: dict[str, set[str]]) -> list[tuple[str, str]]:
    """Return each connection once, as a sorted (a, b) pair list."""
    seen = {tuple(sorted((source, target))) for source, targets in linked.items() for target in targets}
    return sorted(seen)


def _mermaid_overview(grouped: dict[str, list[str]], linked: dict[str, set[str]]) -> str:
    """Render the whole module graph as a Mermaid flowchart.

    Obsidian renders ```mermaid blocks natively, so this puts the architecture in
    the note itself rather than asking the reader to reconstruct it from the
    global graph view. Edges are undirected (`---`): the dependency graph is
    symmetrised when it is lifted to module level, so an arrow would imply a
    direction the data no longer carries.

    ROOT is excluded from these edges (M3): package.json/tsconfig.json/etc.
    are referenced by nearly every module, which is true but content-free
    clutter in a map meant to show real structure. ROOT keeps its own note
    and file list — only its edges are dropped here.
    """
    edges = [pair for pair in _edge_pairs(linked) if _ROOT_MODULE not in pair]
    dropped = 0
    if len(edges) > _MAX_DIAGRAM_EDGES:
        # Keep the edges that carry the most structure: rank by the summed degree
        # of their endpoints, so hub connections survive and leaf-to-leaf noise goes.
        degree = {module: len(targets) for module, targets in linked.items()}
        edges.sort(key=lambda pair: (-(degree.get(pair[0], 0) + degree.get(pair[1], 0)), pair))
        dropped = len(edges) - _MAX_DIAGRAM_EDGES
        edges = sorted(edges[:_MAX_DIAGRAM_EDGES])

    lines = ["```mermaid", "flowchart LR"]
    for module in sorted(grouped, key=lambda m: (m == _ROOT_MODULE, m)):
        lines.append(f'    {_mermaid_id(module)}["{module_title(module)}<br/>{_count_label(len(grouped[module]), "file")}"]')
    for source, target in edges:
        lines.append(f"    {_mermaid_id(source)} --- {_mermaid_id(target)}")
    lines.append("```")
    if dropped:
        lines.append("")
        lines.append(f"_{dropped} lower-traffic connection(s) hidden to keep the diagram readable._")
    return "\n".join(lines)


def _mermaid_local(module: str, linked: dict[str, set[str]], grouped: dict[str, list[str]]) -> str:
    """Render one module and its direct neighbours — the readable 'local graph'.

    A whole-repo picture answers 'how is this organised'; this one answers 'what
    does this touch', which is the question you actually have while reading a
    module. ROOT is excluded from every OTHER module's diagram (M3) — it links
    to nearly everything, which is true but content-free clutter here. ROOT's
    own diagram (module == ROOT) is unaffected, and still shows what it links to.
    """
    candidates = linked.get(module, set())
    if module != _ROOT_MODULE:
        candidates = {m for m in candidates if m != _ROOT_MODULE}
    neighbours = sorted(candidates)[:_MAX_LINKS_IN_NOTE]
    if not neighbours:
        return ""
    lines = ["```mermaid", "flowchart LR"]
    lines.append(f'    {_mermaid_id(module)}["{module_title(module)}"]')
    for neighbour in neighbours:
        lines.append(f'    {_mermaid_id(neighbour)}["{module_title(neighbour)}<br/>{_count_label(len(grouped.get(neighbour, [])), "file")}"]')
    for neighbour in neighbours:
        lines.append(f"    {_mermaid_id(module)} --- {_mermaid_id(neighbour)}")
    lines.append(f"    style {_mermaid_id(module)} stroke-width:3px")
    lines.append("```")
    return "\n".join(lines)


def _frontmatter(fields: dict[str, object], tags: list[str]) -> str:
    """Render YAML frontmatter.

    Tags are what make the vault usable once generated notes live beside
    hand-written ones: Obsidian's graph view can colour or filter on them, so
    `-tag:2brain` shows only your own thinking.
    """
    lines = ["---", "tags:"]
    lines.extend(f"  - {tag}" for tag in tags)
    lines.extend(f"{key}: {value}" for key, value in fields.items())
    lines.append("---")
    return "\n".join(lines)


def _wikilinks(modules: list[str], repo_name: str) -> str:
    """Render module names as Obsidian wikilinks, capped so hubs stay readable."""
    shown = modules[:_MAX_LINKS_IN_NOTE]
    rendered = " · ".join(f"[[{page_name_for(m, repo_name)[:-3]}|{module_title(m)}]]" for m in shown)
    if len(modules) > len(shown):
        rendered += f" · … and {len(modules) - len(shown)} more"
    return rendered or "_(none)_"


def _render_note(
    module: str,
    *,
    entry: dict[str, str],
    members: list[str],
    purposes: dict[str, str],
    linked: list[str],
    repo_name: str,
    diagram: str = "",
) -> str:
    """Compose a module note from its cache `entry` (LLM body + timestamp) plus fresh deterministic parts.

    Everything outside `body` is regenerated on every run, so links and file
    lists stay correct as the codebase moves without spending a single token.
    """
    parts = [
        _frontmatter(
            {"type": "module", "module": module_title(module), "files": len(members), "updated": entry.get("updated", "")},
            ["2brain", "2brain/module", f"project/{repo_name}"],
        ),
        "",
        f"# {module_title(module)}",
        "",
        entry.get("body", "").strip(),
        "",
        "## Connected modules",
    ]
    if diagram:
        parts.extend([diagram, ""])
    parts.extend([
        _wikilinks(linked, repo_name),
        "",
        "## Files",
    ])
    for rel in members:
        purpose = purposes.get(rel, "")
        parts.append(f"- `{rel}`" + (f" — {purpose}" if purpose else ""))
    parts.extend(["", "---", f"[[{index_name_for(repo_name)[:-3]}|← {repo_name} index]]"])
    return "\n".join(parts).rstrip() + "\n"


def _render_index(
    repo_name: str,
    *,
    intro: str,
    grouped: dict[str, list[str]],
    linked: dict[str, set[str]],
    updated: str,
    diagram: str = "",
) -> str:
    """Compose the hub note that every module links back to."""
    parts = [
        _frontmatter(
            {"type": "index", "modules": len(grouped), "updated": updated},
            ["2brain", "2brain/index", f"project/{repo_name}"],
        ),
        "",
        f"# {repo_name}",
        "",
        intro.strip(),
        "",
    ]
    if diagram:
        parts.extend(["## Module map", diagram, ""])
    parts.append("## Modules")
    for module in sorted(grouped, key=lambda m: (m == _ROOT_MODULE, m)):
        members = grouped[module]
        degree = len(linked.get(module, set()))
        parts.append(
            f"- [[{page_name_for(module, repo_name)[:-3]}|{module_title(module)}]] — "
            f"{_count_label(len(members), 'file')}, {_count_label(degree, 'connected module')}"
        )
    return "\n".join(parts).rstrip() + "\n"


@dataclass(frozen=True)
class ModuleSummary:
    """What a module-tier run did. Plan-only runs fill `planned`; real runs fill `written`/`removed`."""

    plan_only: bool
    module_count: int
    target: LlmTarget
    page_count: int = 0
    planned: list[str] = field(default_factory=list)
    written: list[str] = field(default_factory=list)
    removed: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class _Tier:
    """Everything one run derives from its inputs, shared by the write steps."""

    repo_path: str
    repo_name: str
    grouped: dict[str, list[str]]
    linked: dict[str, set[str]]
    page_texts: dict[str, str]
    purposes: dict[str, str]


def _module_prompt(tier: _Tier, module: str) -> str:
    """The LLM prompt for one module note: its files (with purposes) and the modules it links to."""
    members = tier.grouped[module]
    listed = members[:_MAX_FILES_IN_PROMPT]
    file_lines = "\n".join(
        f"- {rel}" + (f" — {tier.purposes.get(rel)}" if tier.purposes.get(rel) else "") for rel in listed
    )
    if len(members) > len(listed):
        file_lines += f"\n- ... and {len(members) - len(listed)} more"
    link_lines = "\n".join(f"- {module_title(m)}" for m in sorted(tier.linked.get(module, set()))) or "- (none)"
    return _MODULE_PROMPT.format(module=module_title(module), files=file_lines, links=link_lines)


def _stale_modules(
    grouped: dict[str, list[str]],
    cache: dict[str, dict[str, str]],
    page_texts: dict[str, str],
    force_all: bool,
) -> list[str]:
    """Modules whose note needs a new LLM body: forced, or their members' pages changed."""
    return [
        module
        for module, members in sorted(grouped.items())
        if force_all or cache.get(module, {}).get("digest") != _member_digest(members, page_texts)
    ]


def _report_plan(tier: _Tier, stale: list[str]) -> None:
    """Print which module notes a real run would regenerate."""
    for module in stale:
        print(f"Modules  : would regenerate {page_name_for(module, tier.repo_name)}  ({module_title(module)})")
    if not stale:
        print("Modules  : nothing to regenerate (all module notes fresh)")


def _write_bodies(
    tier: _Tier, stale: list[str], cache: dict[str, dict[str, str]], target: LlmTarget
) -> tuple[list[str], LlmTarget]:
    """Ask the LLM for each stale module's body; return the note names and the last target used.

    The cache is saved after every body, not once at the end: a run that dies at
    module 25 of 30 must not throw away the 25 it already paid for.
    """
    written: list[str] = []
    progress = Progress(len(stale), "Modules")
    for module in stale:
        members = tier.grouped[module]
        text, target = call_llm(_module_prompt(tier, module), target)
        cache[module] = {
            "digest": _member_digest(members, tier.page_texts),
            "body": text.strip(),
            "updated": now_iso(),
        }
        _save_cache(tier.repo_path, cache)
        written.append(page_name_for(module, tier.repo_name))
        progress.step(f"{module_title(module)}  ({_count_label(len(members), 'file')})")
    return written, target


def _write_notes(tier: _Tier, out_dir: Path, cache: dict[str, dict[str, str]]) -> None:
    """Re-render every module note, not just the regenerated ones.

    Links and file lists are deterministic, so keeping them current across the
    whole tier is free.
    """
    for module, members in tier.grouped.items():
        note = _render_note(
            module,
            entry=cache.get(module, {}),
            members=members,
            purposes=tier.purposes,
            linked=sorted(tier.linked.get(module, set())),
            repo_name=tier.repo_name,
            diagram=_mermaid_local(module, tier.linked, tier.grouped),
        )
        (out_dir / page_name_for(module, tier.repo_name)).write_text(note, encoding="utf-8")


def _write_index(
    tier: _Tier,
    out_dir: Path,
    cache: dict[str, dict[str, str]],
    force_all: bool,
    target: LlmTarget,
) -> tuple[list[str], LlmTarget]:
    """Write the hub note, asking the LLM for a new intro only when the module set changed.

    Returns the index note name as a one-element list when it was regenerated
    (else empty), plus the last target used.
    """
    repo_name = tier.repo_name
    intro = cache.get("__index__", {}).get("body", "")
    index_digest = _member_digest(sorted(tier.grouped), {m: "" for m in tier.grouped})
    written: list[str] = []
    if force_all or not intro or cache.get("__index__", {}).get("digest") != index_digest:
        module_lines = "\n".join(f"- {module_title(m)} ({len(v)} files)" for m, v in sorted(tier.grouped.items()))
        text, target = call_llm(_INDEX_PROMPT.format(repo=repo_name, modules=module_lines), target)
        intro = text.strip()
        cache["__index__"] = {"digest": index_digest, "body": intro, "updated": now_iso()}
        written.append(index_name_for(repo_name))
        print(f"Modules  : wrote {index_name_for(repo_name)}")
    (out_dir / index_name_for(repo_name)).write_text(
        _render_index(
            repo_name,
            intro=intro,
            grouped=tier.grouped,
            linked=tier.linked,
            updated=cache.get("__index__", {}).get("updated", ""),
            diagram=_mermaid_overview(tier.grouped, tier.linked),
        ),
        encoding="utf-8",
    )
    return written, target


def generate(
    repo_path: str,
    target: LlmTarget,
    *,
    grouped: dict[str, list[str]],
    adjacency: dict[str, set[str]],
    page_texts: dict[str, str],
    force_all: bool = False,
    plan_only: bool = False,
) -> ModuleSummary:
    """Generate/update the module tier and return a summary.

    `page_texts` maps repo-relative source paths to their generated per-file wiki
    page. Module notes are written from those summaries rather than from source,
    which is what keeps this tier roughly 25 LLM calls instead of 900.
    """
    if not grouped:
        raise ValueError("no modules to document — the wiki produced no documentable files")

    repo_name = repo_display_name(repo_path)
    tier = _Tier(
        repo_path=repo_path,
        repo_name=repo_name,
        grouped=grouped,
        linked=module_adjacency(grouped, adjacency),
        page_texts=page_texts,
        purposes={rel: file_purpose(text) for rel, text in page_texts.items()},
    )
    cache = _load_cache(repo_path)
    stale = _stale_modules(grouped, cache, page_texts, force_all)

    if plan_only:
        _report_plan(tier, stale)
        return ModuleSummary(plan_only=True, module_count=len(grouped), target=target, planned=stale)

    out_dir = modules_dir(repo_path)
    out_dir.mkdir(parents=True, exist_ok=True)

    written, target = _write_bodies(tier, stale, cache, target)
    _write_notes(tier, out_dir, cache)
    index_written, target = _write_index(tier, out_dir, cache, force_all, target)
    written.extend(index_written)

    valid = {page_name_for(m, repo_name) for m in grouped} | {index_name_for(repo_name)}
    removed = prune_markdown(out_dir, valid)
    for name in removed:
        print(f"Modules  : pruned {name}")
    for key in set(cache) - set(grouped) - {"__index__"}:
        cache.pop(key, None)
    _save_cache(repo_path, cache)

    return ModuleSummary(
        plan_only=False,
        module_count=len(grouped),
        target=target,
        page_count=len(valid),
        written=written,
        removed=removed,
    )


def mirror_to_vault(repo_path: str, vault_path: Path) -> Path:
    """Mirror the module tier into the vault under Projects/<repo>/Generated/Modules/."""
    return mirror_layer(modules_dir(repo_path), repo_path, vault_path, "Modules", "module tier")
