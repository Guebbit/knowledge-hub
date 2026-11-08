"""
Living wiki generator for 2brain (Karpathy / DeepWiki-style llm-wiki concept).

Turns the graphify dependency graph into readable per-file wiki pages plus a
top-level overview, written to <repo>/<OUT_DIR>/llm-wiki/.

Incrementality is the core design:
- only changed files (git diff vs the .2brain-state.json baseline) are candidates
- the changed set is expanded to graph neighbors up to 2 hops
- a page whose source hash is unchanged is skipped
- a page whose source changed but whose signature (repo/signature.py) did not is
  kept: a body-only edit costs no LLM call
- a page whose source moved is carried to its new path, not regenerated

Pages mirror the source tree with `.md` appended (src/auth/login.ts →
llm-wiki/src/auth/login.ts.md), so the page path for a file is derivable
without knowing any naming rule and can never collide.

AUDIENCE: this tier is written for machines. One page per source file is the
right granularity for the semantic index and REPO_CONTEXT.md — an AI resolves a
question without opening the file — and the wrong granularity for a human, who
would face hundreds of near-identical notes. So per-file pages stay in the repo
and are never mirrored into the vault; repo/modules.py builds the human-facing
tier on top of them. See docs/2brain-internals.md §8.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field, replace
from enum import Enum
from pathlib import Path

from repo import git
from repo.scope import Scope
from repo.signature import Declaration, signature_of
from repo.validate import CheckKind, Problem, correction_prompt, format_problems, validate_page
from repo.vault import repo_display_name
from shared import config
from shared.config import GENERATED_DIR_PREFIXES
from shared.progress import Progress
from shared.providers import LlmTarget, call_llm
from shared.utils import now_iso

_LLM_WIKI_SUBPATH = Path(config.LLM_WIKI_DIR)
_OVERVIEW_FILENAME = "OVERVIEW.md"
_FRONTMATTER_FENCE = "---"
# Only these keys are written, and only these are trusted when read back. A page
# is regenerated from its source, never hand-edited, so an unknown key means a
# stale page from an older version rather than something to preserve.
_FRONTMATTER_KEYS = ("source", "sha256", "signature", "generated_at", "model")
# graph.json is graphify's own output, so it lives in the nested graphify dir.
_GRAPH_JSON_SUBPATH = Path(config.GRAPH_JSON)

_NEIGHBOR_HOPS = 2
# Correction rounds after a page fails validation. One: a second round rarely
# fixes what the first did not, and each is a full LLM call.
_MAX_CORRECTIONS = 1
# Problem kinds that earn a correction round. Relationship and empty-section
# checks run but are not enforced until tuned on a real repo: a false positive
# costs an LLM call per page.
_ENFORCED_KINDS = frozenset({CheckKind.STRUCTURE, CheckKind.SYMBOL})
_MAX_FILE_CHARS = 12000
_MAX_NEIGHBORS_IN_PROMPT = 15
_MAX_OVERVIEW_FILES = 60
# Files already written in the format a page would be written in. This tier
# exists to turn code into prose; run against prose it produces a paraphrase
# that is longer and less accurate than its input — on the 2026-09-13 run every
# such page came out *larger* than the file it described (docs/ollama.md:
# 2,208 -> 2,365 bytes). Worse, generated pages were the only route into the
# semantic index, so the paraphrase was searchable and the document was not.
# These files stay documented; index.py indexes them as themselves.
_PROSE_SUFFIXES = (".md", ".markdown", ".rst", ".txt")

_PAGE_PROMPT = """You are writing one page of a living wiki that documents a codebase for both humans and AI assistants.

Write a concise Markdown wiki page for the file `{rel_path}`.

Structure:
# {rel_path}
## Purpose — one short paragraph: what this file does and why it exists.
## Key elements — bullet list of the important functions/classes/exports and what each does.
## Relationships — how it interacts with its graph neighbors (listed below). Only mention real interactions.
## Notes — gotchas, conventions, or anything non-obvious. Omit this section if there is nothing meaningful.

Graph neighbors (files related via the dependency graph):
{neighbors}

File content:
```
{content}
```

Rules:
- Output ONLY the Markdown page, no preamble, no code fences around the whole page.
- Be factual: describe only what is visible in the content. Never invent behavior.
- Keep it short — this page is read to AVOID reading the file itself."""

_OVERVIEW_PROMPT = """You are writing the top-level overview page of a living wiki for a codebase.

Write a concise Markdown page titled "# Repository Overview" that orients a first-time reader (human or AI):
- What the repository appears to do (infer only from the evidence below).
- The main areas/modules and how they relate.
- Where to start reading.

Documented files (from the dependency graph):
{files}

Graph summary:
{graph_summary}

Rules:
- Output ONLY the Markdown page, no preamble.
- Be factual and short. Never invent features that are not evidenced."""


def llm_wiki_dir(repo_path: str) -> Path:
    """Return the llm-wiki output directory for a repository."""
    return Path(repo_path) / _LLM_WIKI_SUBPATH


def render_frontmatter(fields: dict[str, str]) -> str:
    """Render the page header. Deliberately not YAML — see split_frontmatter."""
    lines = [_FRONTMATTER_FENCE]
    lines.extend(f"{key}: {fields[key]}" for key in _FRONTMATTER_KEYS if fields.get(key))
    lines.append(_FRONTMATTER_FENCE)
    return "\n".join(lines) + "\n\n"


def split_frontmatter(text: str) -> tuple[dict[str, str], str]:
    """Split a page into (frontmatter fields, body). Missing header → ({}, text).

    A hand-rolled `key: value` reader rather than a YAML parse, for two reasons.
    It keeps this tier dependency-free, and the values are ours: five known keys
    holding a path, hex digests, an ISO timestamp and a `provider:model` string.
    That last one is why the split is on the *first* colon only — `ollama:qwen3:8b`
    is a legal value and a naive split would truncate it.

    The strictness matters more than the parsing. A generated body may legally
    open with `---` as a horizontal rule, so a block only counts as frontmatter
    when every line in it is a recognised `key: value` pair. A page that opens
    with a rule is read as having no frontmatter, which makes it look stale and
    costs one regeneration — the safe direction to fail.
    """
    if not text.startswith(_FRONTMATTER_FENCE + "\n"):
        return {}, text
    rest = text[len(_FRONTMATTER_FENCE) + 1 :]
    end = rest.find("\n" + _FRONTMATTER_FENCE + "\n")
    if end == -1:
        return {}, text

    fields: dict[str, str] = {}
    for line in rest[:end].splitlines():
        key, sep, value = line.partition(":")
        if not sep or key.strip() not in _FRONTMATTER_KEYS:
            return {}, text
        fields[key.strip()] = value.strip()

    body = rest[end + len(_FRONTMATTER_FENCE) + 2 :]
    return fields, body.lstrip("\n")


def page_frontmatter(path: Path) -> dict[str, str]:
    """Read one page's frontmatter from disk; {} when absent or unreadable."""
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return {}
    return split_frontmatter(text)[0]


def page_path_for(rel_path: str) -> str:
    """Return the page path for a source file, relative to the llm-wiki dir.

    The source tree is mirrored and `.md` appended (src/a.ts → src/a.ts.md).
    The previous scheme flattened separators (src/a.ts → src_a_ts.md), which
    was both lossy and ambiguous: `scripts/repo/wiki.py`, `scripts/repo_wiki.py`
    and `scripts/repo/wiki_py` all mapped onto the same file, so one silently
    overwrote the others. Mirroring borrows the filesystem's own uniqueness
    guarantee, and makes the mapping invertible (strip the `.md`) — an
    assistant that knows the source path knows the page path with no rule to
    look up, which is what gets this tier actually used.
    """
    return rel_path + ".md"


def _hash_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _node_path(node: object) -> str | None:
    """Extract a repo-relative file path from a graph node of unknown shape.

    `source_file` comes first: graphify 0.9.x emits symbol-level nodes whose
    `id` is a mangled slug ("husky_applypatch_msg"), not a path — trusting `id`
    there yields a file set that matches nothing on disk. `id`/`name` stay last
    for older graphs whose nodes carried the path in one of those keys.
    """
    if isinstance(node, str):
        return node
    if not isinstance(node, dict):
        return None
    for key in ("source_file", "path", "file", "file_path", "filepath", "id", "name"):
        value = node.get(key)
        if isinstance(value, str) and value:
            return value
    return None


def _node_id(node: object) -> str | None:
    """Extract the identifier that graph edges use to reference this node."""
    if isinstance(node, str):
        return node
    if not isinstance(node, dict):
        return None
    for key in ("id", "name", "path", "file"):
        value = node.get(key)
        if isinstance(value, str) and value:
            return value
    return None


def _edge_endpoints(edge: object) -> tuple[str, str] | None:
    """Extract (source, target) file identifiers from a graph edge of unknown shape."""
    if not isinstance(edge, dict):
        return None
    for src_key, dst_key in (("source", "target"), ("from", "to"), ("src", "dst")):
        src = edge.get(src_key)
        dst = edge.get(dst_key)
        if isinstance(src, str) and isinstance(dst, str) and src and dst:
            return src, dst
    return None


def _read_graph_data(graph_path: Path) -> dict[str, object] | None:
    """graph.json parsed as an object, or None when missing, corrupt, or not an object."""
    if not graph_path.exists():
        return None
    try:
        data = json.loads(graph_path.read_text(encoding="utf-8", errors="replace"))
    except json.JSONDecodeError:
        return None
    return data if isinstance(data, dict) else None


def _read_nodes(raw_nodes: object) -> tuple[set[str], dict[str, str]]:
    """(file paths, node id → file path) from the graph's node list.

    Edges reference nodes by id, which is not the file path on symbol-level
    graphs — the mapping lets endpoints be resolved back to files.
    """
    files: set[str] = set()
    path_by_id: dict[str, str] = {}
    if not isinstance(raw_nodes, list):
        return files, path_by_id
    for node in raw_nodes:
        path = _node_path(node)
        if not path:
            continue
        path = path.lstrip("./")
        files.add(path)
        node_id = _node_id(node)
        if node_id:
            path_by_id[node_id] = path
    return files, path_by_id


# graphify writes `source_location` as "L42" (sometimes a range like "L42-L60").
_LOCATION_LINE = re.compile(r"\d+")


def _declaration_of(node: object) -> tuple[str, Declaration] | None:
    """(file path, declaration) for a definition node, or None for anything else.

    The file-level node (label = the filename, kind `file`) is the file itself,
    not something declared in it, so it is skipped. Nodes without a readable
    line are skipped too: a declaration that cannot be located cannot be hashed.
    """
    if not isinstance(node, dict):
        return None
    path, label = _node_path(node), node.get("label")
    location = node.get("source_location")
    if not path or not isinstance(label, str) or not isinstance(location, str):
        return None
    path = path.lstrip("./")
    metadata = node.get("metadata")
    is_file_node = isinstance(metadata, dict) and metadata.get("kind") == "file"
    line = _LOCATION_LINE.search(location)
    if is_file_node or label == Path(path).name or not line:
        return None
    return path, Declaration(label=label, line=int(line.group(0)))


@dataclass(frozen=True)
class GraphDeclarations:
    """What graph.json says is declared in each file, and the commit it was built at."""

    built_at_commit: str
    by_file: dict[str, list[Declaration]]


def load_declarations(repo_path: str) -> GraphDeclarations:
    """Per-file declarations from graph.json; empty when the graph is missing or unreadable.

    Shares `_read_graph_data` and `_node_path` with `load_graph`, so both read
    the same file the same way.
    """
    data = _read_graph_data(Path(repo_path) / _GRAPH_JSON_SUBPATH)
    if data is None:
        return GraphDeclarations("", {})
    by_file: dict[str, list[Declaration]] = {}
    raw_nodes = data.get("nodes")
    for node in raw_nodes if isinstance(raw_nodes, list) else []:
        found = _declaration_of(node)
        if found:
            by_file.setdefault(found[0], []).append(found[1])
    commit = data.get("built_at_commit")
    return GraphDeclarations(commit if isinstance(commit, str) else "", by_file)


def _dirty_files(repo_path: str) -> set[str] | None:
    """Repo-relative paths with uncommitted changes, or None when git cannot say.

    `status --porcelain -z`: stable machine format, NUL-separated and never
    quoted, so odd filenames survive. A rename or copy entry is followed by an
    extra entry holding the old path.
    https://git-scm.com/docs/git-status#_porcelain_format_version_1
    """
    result = git.capture(repo_path, ["status", "--porcelain", "-z"])
    if result.returncode != 0:
        return None
    dirty: set[str] = set()
    entries = iter(result.stdout.split("\0"))
    for entry in entries:
        if len(entry) < 4:
            continue
        dirty.add(entry[3:])
        if entry[0] in "RC":
            dirty.add(next(entries, ""))
    return dirty


def trusted_declarations(repo_path: str) -> dict[str, list[Declaration]]:
    """Declarations that still describe the file on disk; {} when the graph may be stale.

    Graphify reads the working tree and stamps the HEAD commit it ran at. Its
    line numbers are only right while HEAD has not moved and the file is clean.
    Otherwise they point at the wrong lines and a signature built from them is
    garbage, so nothing is trusted and callers fall back to the content hash.
    """
    graph = load_declarations(repo_path)
    if not graph.built_at_commit or graph.built_at_commit != git.resolve_head(repo_path):
        return {}
    dirty = _dirty_files(repo_path)
    if dirty is None:
        return {}
    return {path: found for path, found in graph.by_file.items() if path not in dirty}


def _build_adjacency(raw_edges: object, path_by_id: dict[str, str]) -> dict[str, set[str]]:
    """Undirected file → neighbor-files map from the graph's edge list."""
    adjacency: dict[str, set[str]] = {}
    if not isinstance(raw_edges, list):
        return adjacency
    for edge in raw_edges:
        endpoints = _edge_endpoints(edge)
        if not endpoints:
            continue
        src = path_by_id.get(endpoints[0], endpoints[0]).lstrip("./")
        dst = path_by_id.get(endpoints[1], endpoints[1]).lstrip("./")
        # Symbol-level graphs produce many intra-file edges; a file being its
        # own neighbor adds nothing to a wiki page's Relationships section.
        if src == dst:
            continue
        adjacency.setdefault(src, set()).add(dst)
        adjacency.setdefault(dst, set()).add(src)
    return adjacency


def load_graph(repo_path: str) -> tuple[set[str], dict[str, set[str]]]:
    """Load graphify's graph.json → (file set, undirected adjacency map).

    Parses defensively: node/edge key names vary across graphify versions.
    Returns empty structures when the graph file is missing or unreadable.
    """
    data = _read_graph_data(Path(repo_path) / _GRAPH_JSON_SUBPATH)
    if data is None:
        return set(), {}
    files, path_by_id = _read_nodes(data.get("nodes") or data.get("files") or [])
    raw_edges = data.get("edges") or data.get("links") or data.get("relations") or []
    return files, _build_adjacency(raw_edges, path_by_id)


def expand_neighbors(seeds: set[str], adjacency: dict[str, set[str]], hops: int = _NEIGHBOR_HOPS) -> set[str]:
    """Expand a file set to its graph neighbors up to `hops` hops (BFS)."""
    expanded = set(seeds)
    frontier = set(seeds)
    for _ in range(max(0, hops)):
        next_frontier: set[str] = set()
        for node in frontier:
            next_frontier.update(adjacency.get(node, set()) - expanded)
        if not next_frontier:
            break
        expanded.update(next_frontier)
        frontier = next_frontier
    return expanded


def is_documentable(repo: Path, rel_path: str, scope: Scope | None = None) -> bool:
    """Only document real, non-empty repo files in scope and not generated artifacts.

    Emptiness is judged on content, not size on disk: a file holding one newline
    is as empty as a zero-byte one. Deliberately *only* emptiness — a byte-size
    floor would also drop small-but-load-bearing files (a constants module, a
    tiny entry point), and size measures how much prose a model can write about
    a file, not how much the file matters. A file with no content cannot be
    described, so skipping it removes an LLM call and a page that would
    otherwise compete in retrieval saying nothing: the 2026-09-13 run generated
    877 bytes about an empty __init__.py, and that page then outranked the
    module that answered the query.
    """
    if scope is not None and not scope.matches(rel_path):
        return False
    # GENERATED_DIR_PREFIXES is the shared 2brain-generated set; .git/ is added
    # here because the wiki also must never document version-control internals.
    if rel_path.startswith(GENERATED_DIR_PREFIXES + (".git/",)):
        return False
    path = repo / rel_path
    if not path.is_file():
        return False
    try:
        with path.open("rb") as handle:
            head = handle.read(4096)
            if b"\0" in head:
                return False
            # A short read that is all whitespace can still precede content, so
            # only a file that ends within this read is safe to call empty.
            return bool(head.strip()) or path.stat().st_size > len(head)
    except OSError:
        return False


def is_prose(rel_path: str) -> bool:
    """True when a file is its own documentation and needs no generated page.

    Such files stay in `candidates` — they are documented, just not by a page —
    so they keep counting toward the module tier and reach the semantic index
    directly. Only page generation skips them.
    """
    return rel_path.lower().endswith(_PROSE_SUFFIXES)


def _read_truncated(path: Path) -> str:
    text = path.read_text(encoding="utf-8", errors="replace")
    if len(text) > _MAX_FILE_CHARS:
        text = text[:_MAX_FILE_CHARS] + "\n... [truncated]"
    return text


def _model_label(target: LlmTarget) -> str:
    """The provider:model string stamped into a page's frontmatter."""
    return f"{target.provider}:{target.model}"


@dataclass(frozen=True)
class PageResult:
    """A generated page body, the target that answered, and how validation went."""

    body: str
    target: LlmTarget
    corrected: bool
    # Problems still present after the last allowed correction; empty for a good page.
    unresolved: list[Problem]


def _enforced(problems: list[Problem]) -> list[Problem]:
    """The subset of problems that justify a correction round."""
    return [p for p in problems if p.kind in _ENFORCED_KINDS]


def _generate_page(repo: Path, rel_path: str, neighbors: set[str], target: LlmTarget) -> PageResult:
    """Ask the LLM for one wiki page, then validate it and ask for corrections.

    Validation checks the answer against the file and its graph neighbors. Only
    the problems go back to the model, at most `_MAX_CORRECTIONS` times. A page
    still wrong after that is kept, not dropped: one imperfect page must not
    abort a 400-page run, and a placeholder would be worse than a flawed page.
    """
    ranked = sorted(neighbors)[:_MAX_NEIGHBORS_IN_PROMPT]
    neighbor_lines = "\n".join(f"- {n}" for n in ranked) or "- (none)"
    content = _read_truncated(repo / rel_path)
    prompt = _PAGE_PROMPT.format(rel_path=rel_path, neighbors=neighbor_lines, content=content)
    text, used = call_llm(prompt, target)
    body = text.strip() + "\n"
    problems = _enforced(validate_page(body, rel_path, content, set(ranked)))
    corrected = False
    for _ in range(_MAX_CORRECTIONS if problems else 0):
        text, used = call_llm(correction_prompt(prompt, body, problems), used)
        body, corrected = text.strip() + "\n", True
        problems = _enforced(validate_page(body, rel_path, content, set(ranked)))
    return PageResult(body, used, corrected, problems)


def _generate_overview(
    files: list[str], adjacency: dict[str, set[str]], target: LlmTarget
) -> tuple[str, LlmTarget]:
    """Ask the LLM for the top-level overview page; return its body and the target that answered."""
    listed = files[:_MAX_OVERVIEW_FILES]
    file_lines = "\n".join(f"- {f}" for f in listed)
    if len(files) > _MAX_OVERVIEW_FILES:
        file_lines += f"\n- ... and {len(files) - _MAX_OVERVIEW_FILES} more"
    hubs = sorted(adjacency, key=lambda node: len(adjacency[node]), reverse=True)[:10]
    graph_summary = "\n".join(f"- {node} connects to {len(adjacency[node])} files" for node in hubs) or "- (no edges)"
    prompt = _OVERVIEW_PROMPT.format(files=file_lines, graph_summary=graph_summary)
    text, used = call_llm(prompt, target)
    return text.strip() + "\n", used


def _prune_stale_pages(repo_path: str, valid_pages: set[str]) -> list[str]:
    """Delete wiki pages whose source file no longer exists; return removed paths."""
    out_dir = llm_wiki_dir(repo_path)
    if not out_dir.exists():
        return []
    removed: list[str] = []
    keep = valid_pages | {_OVERVIEW_FILENAME}
    for page in out_dir.rglob("*.md"):
        rel = page.relative_to(out_dir).as_posix()
        if rel not in keep:
            page.unlink()
            removed.append(rel)
    # Mirroring the source tree means a deleted page can strand an empty
    # directory. Walk deepest-first so nested empties collapse in one pass.
    for directory in sorted((d for d in out_dir.rglob("*") if d.is_dir()), reverse=True):
        if not any(directory.iterdir()):
            directory.rmdir()
    return sorted(removed)


class PageState(Enum):
    """How an existing page relates to the source it documents."""

    FRESH = "fresh"
    BODY_ONLY = "body-only"
    RENAMED = "renamed"
    STALE = "stale"
    MISSING = "missing"


def classify_page(stored: dict[str, str], content_hash: str, signature: str) -> PageState:
    """Compare a page's own frontmatter with the source's current fingerprints.

    State lives in the page, not in a sidecar cache: no page, no hash, no
    freshness. A page without a `signature` key predates this scheme and is
    STALE. Generated output is disposable, so there is no migration.
    """
    if not stored:
        return PageState.MISSING
    if "signature" not in stored:
        return PageState.STALE
    if stored.get("sha256") == content_hash:
        return PageState.FRESH
    if stored["signature"] == signature:
        return PageState.BODY_ONLY
    return PageState.STALE


@dataclass(frozen=True)
class PagePlan:
    """What to do about one target file's page, and the fingerprints to stamp on it."""

    rel_path: str
    content_hash: str
    signature: str
    state: PageState
    # Source path the page is carried over from; set only when state is RENAMED.
    renamed_from: str | None = None

    @property
    def needs_llm(self) -> bool:
        """True when only a fresh LLM call can bring this page up to date."""
        return self.state in (PageState.STALE, PageState.MISSING)


@dataclass(frozen=True)
class PageCounts:
    """How many pages ended in each state; printed as the end-of-run summary."""

    fresh: int = 0
    body_only: int = 0
    renamed: int = 0
    regenerated: int = 0
    # Pages that needed a correction round, and pages still invalid after it.
    corrected: int = 0
    unresolved: int = 0

    def render(self) -> str:
        """The one-line summary."""
        return (
            f"{self.fresh} fresh, {self.body_only} body-only (skipped), "
            f"{self.renamed} renamed, {self.regenerated} regenerated "
            f"({self.corrected} corrected, {self.unresolved} unresolved)"
        )


def count_states(plan: list[PagePlan]) -> PageCounts:
    """Tally a plan by outcome."""
    states = [p.state for p in plan]
    return PageCounts(
        fresh=states.count(PageState.FRESH),
        body_only=states.count(PageState.BODY_ONLY),
        renamed=states.count(PageState.RENAMED),
        regenerated=sum(p.needs_llm for p in plan),
    )


@dataclass(frozen=True)
class WikiSummary:
    """What a wiki run did. Dry runs fill `planned`; real runs fill `written`/`removed`."""

    dry_run: bool
    page_count: int
    # Handed to the module tier so it can group the documented set and lift the
    # file-level dependency graph to module level.
    candidates: list[str]
    adjacency: dict[str, set[str]]
    # The target that answered last — differs from the requested one after a
    # credential fallback, and is what later layers should keep using.
    target: LlmTarget
    planned: list[str] = field(default_factory=list)
    written: list[str] = field(default_factory=list)
    removed: list[str] = field(default_factory=list)
    counts: PageCounts = field(default_factory=PageCounts)


def _documentable_candidates(repo: Path, graph_files: set[str], scope: Scope | None) -> list[str]:
    """Sorted graph files worth documenting, or a ValueError saying why there are none."""
    candidates = sorted(f for f in graph_files if is_documentable(repo, f, scope))
    if candidates:
        return candidates
    if scope is not None and not scope.is_empty:
        raise ValueError(
            f"no documentable files left after applying the scope ({scope.describe()}) — "
            f"widen it in {config.OUT_DIR}/../.2brainignore or re-run with --rescope"
        )
    raise ValueError("no documentable files found in the dependency graph")


def _select_targets(
    candidates: list[str],
    page_candidates: list[str],
    adjacency: dict[str, set[str]],
    changed_files: set[str] | None,
    force_all: bool,
) -> set[str]:
    """Files whose pages are worth checking: everything, or the changed set plus graph neighbors."""
    if force_all or changed_files is None:
        return set(page_candidates)
    seeds = changed_files & set(candidates)
    return expand_neighbors(seeds, adjacency) & set(page_candidates)


def _pages_by_hash(out_dir: Path) -> dict[str, str]:
    """Source hash → source path, for every page already on disk."""
    found: dict[str, str] = {}
    for page in out_dir.rglob("*.md"):
        fields = page_frontmatter(page)
        if fields.get("sha256") and fields.get("source"):
            found[fields["sha256"]] = fields["source"]
    return found


def _rename_origin(
    content_hash: str, by_hash: dict[str, str], live: set[str], claimed: set[str]
) -> str | None:
    """The old source path whose page this file's content now owns, if any.

    A hash match counts as a move only when the old path is gone from the
    documented set. Otherwise it is a copy, and the original keeps its page.
    Each old page can be carried once.
    """
    origin = by_hash.get(content_hash)
    if origin is None or origin in live or origin in claimed:
        return None
    return origin


def _plan_one(
    repo: Path,
    out_dir: Path,
    rel_path: str,
    declarations: dict[str, list[Declaration]],
    force_all: bool,
) -> PagePlan:
    """The page state for one file, before any rename lookup."""
    raw = (repo / rel_path).read_bytes()
    text = raw.decode("utf-8", errors="replace")
    signature = signature_of(text, declarations.get(rel_path, []))
    content_hash = _hash_bytes(raw)
    if force_all:
        return PagePlan(rel_path, content_hash, signature, PageState.STALE)
    stored = page_frontmatter(out_dir / page_path_for(rel_path))
    return PagePlan(rel_path, content_hash, signature, classify_page(stored, content_hash, signature))


def _plan_pages(
    repo: Path,
    targets: set[str],
    live: set[str],
    declarations: dict[str, list[Declaration]],
    force_all: bool,
) -> list[PagePlan]:
    """A PagePlan for each target, with moved files recognised as renames.

    `live` is every file that still has a page, so a hash match against one of
    them is a copy and never a rename.
    """
    out_dir = llm_wiki_dir(str(repo))
    by_hash = {} if force_all else _pages_by_hash(out_dir)
    claimed: set[str] = set()
    plan: list[PagePlan] = []
    for rel_path in sorted(targets):
        item = _plan_one(repo, out_dir, rel_path, declarations, force_all)
        origin = _rename_origin(item.content_hash, by_hash, live, claimed) if item.state is PageState.MISSING else None
        if origin is not None:
            claimed.add(origin)
            item = PagePlan(item.rel_path, item.content_hash, item.signature, PageState.RENAMED, origin)
        plan.append(item)
    return plan


def _stamp(page: Path, updates: dict[str, str], retitle: tuple[str, str] | None = None) -> None:
    """Rewrite a page's frontmatter in place; optionally swap its `# old` title for `# new`."""
    fields, body = split_frontmatter(page.read_text(encoding="utf-8", errors="replace"))
    fields.update(updates)
    if retitle and body.startswith(f"# {retitle[0]}"):
        body = f"# {retitle[1]}" + body[len(retitle[0]) + 2 :]
    page.write_text(render_frontmatter(fields) + body, encoding="utf-8")


def _carry_page(out_dir: Path, item: PagePlan) -> str:
    """Move a renamed file's page to its new path and re-stamp it; return the new page path."""
    old = out_dir / page_path_for(item.renamed_from or "")
    new_rel = page_path_for(item.rel_path)
    new = out_dir / new_rel
    new.parent.mkdir(parents=True, exist_ok=True)
    old.replace(new)
    updates = {"source": item.rel_path, "sha256": item.content_hash, "signature": item.signature}
    _stamp(new, updates, retitle=(item.renamed_from or "", item.rel_path))
    return new_rel


def _apply_cheap_states(out_dir: Path, plan: list[PagePlan]) -> list[str]:
    """Settle every page that needs no LLM; return the page paths that were moved.

    BODY_ONLY keeps its page and only bumps the stored hash, so the next run
    reads it as FRESH. RENAMED carries the page to the new path.
    """
    moved: list[str] = []
    for item in plan:
        if item.state is PageState.BODY_ONLY:
            _stamp(out_dir / page_path_for(item.rel_path), {"sha256": item.content_hash})
        elif item.state is PageState.RENAMED:
            moved.append(_carry_page(out_dir, item))
    return moved


def _write_page(out_dir: Path, item: PagePlan, result: PageResult) -> str:
    """Write one generated page with its provenance; return its page path."""
    page_rel = page_path_for(item.rel_path)
    page_file = out_dir / page_rel
    page_file.parent.mkdir(parents=True, exist_ok=True)
    header = render_frontmatter(
        {
            "source": item.rel_path,
            "sha256": item.content_hash,
            "signature": item.signature,
            "generated_at": now_iso(),
            "model": _model_label(result.target),
        }
    )
    page_file.write_text(header + result.body, encoding="utf-8")
    return page_rel


@dataclass(frozen=True)
class WriteOutcome:
    """What `_write_pages` produced: pages, the last target, and validation tallies."""

    written: list[str]
    target: LlmTarget
    corrected: int
    unresolved: int


def _write_pages(
    repo: Path,
    out_dir: Path,
    plan: list[PagePlan],
    adjacency: dict[str, set[str]],
    target: LlmTarget,
) -> WriteOutcome:
    """Generate and write each page that needs the LLM.

    Each page is written with its own provenance the moment its LLM call returns,
    so a run interrupted at page 300 of 430 keeps all 300 with nothing else
    needing to be flushed in step to prove it. A page that is still invalid
    after its correction round is written anyway, with a warning.
    """
    pending = [item for item in plan if item.needs_llm]
    written: list[str] = []
    corrected = unresolved = 0
    progress = Progress(len(pending), "LLM Wiki")
    for item in pending:
        result = _generate_page(repo, item.rel_path, adjacency.get(item.rel_path, set()), target)
        target = result.target
        written.append(_write_page(out_dir, item, result))
        corrected += result.corrected
        if result.unresolved:
            unresolved += 1
            print(f"LLM Wiki : warning: {item.rel_path} still has problems:\n{format_problems(result.unresolved)}")
        progress.step(item.rel_path)
    return WriteOutcome(written, target, corrected, unresolved)


def _write_overview(
    overview_path: Path, candidates: list[str], adjacency: dict[str, set[str]], target: LlmTarget
) -> LlmTarget:
    """Write OVERVIEW.md and return the target that answered.

    No `source`/`sha256`: the overview summarises the whole documented set
    rather than one file, so there is nothing to hash it against.
    """
    body, target = _generate_overview(candidates, adjacency, target)
    overview_path.write_text(
        render_frontmatter({"generated_at": now_iso(), "model": _model_label(target)}) + body,
        encoding="utf-8",
    )
    print(f"LLM Wiki : wrote {_OVERVIEW_FILENAME}")
    return target


def _report_dry_run(plan: list[PagePlan]) -> None:
    """Print which pages a real run would regenerate."""
    pending = [item for item in plan if item.needs_llm]
    for item in pending:
        print(f"LLM Wiki : would regenerate {page_path_for(item.rel_path)}  ({item.rel_path})")
    if not pending:
        print("LLM Wiki : nothing to regenerate (all pages fresh)")


def generate(
    repo_path: str,
    target: LlmTarget,
    *,
    changed_files: set[str] | None,
    force_all: bool = False,
    dry_run: bool = False,
    scope: Scope | None = None,
) -> WikiSummary:
    """Generate/update the wiki incrementally and return a summary.

    changed_files=None means "no usable baseline" → consider every graph file
    (the hash cache still prevents regenerating unchanged pages).
    """
    repo = Path(repo_path)
    graph_files, adjacency = load_graph(repo_path)
    if not graph_files and not adjacency:
        raise FileNotFoundError(
            f"graph not found or empty: {repo / _GRAPH_JSON_SUBPATH} — run '2brain graph <repo>' first"
        )
    graph_files.update(adjacency)

    candidates = _documentable_candidates(repo, graph_files, scope)
    # Prose files are documented as themselves: they stay in `candidates` (so the
    # module tier still counts them and index.py still indexes them) but never
    # become a page, so they are subtracted here rather than above.
    page_candidates = [f for f in candidates if not is_prose(f)]
    targets = _select_targets(candidates, page_candidates, adjacency, changed_files, force_all)
    plan = _plan_pages(repo, targets, set(page_candidates), trusted_declarations(repo_path), force_all)
    counts = count_states(plan)

    # Built from page_candidates, so a file that used to get a page and no longer
    # does (prose, or newly emptied) has its stale page pruned below.
    valid_pages = {page_path_for(f) for f in page_candidates}

    if dry_run:
        _report_dry_run(plan)
        return WikiSummary(
            dry_run=True,
            page_count=len(valid_pages),
            candidates=candidates,
            adjacency=adjacency,
            target=target,
            planned=[item.rel_path for item in plan if item.needs_llm],
            counts=counts,
        )

    out_dir = llm_wiki_dir(repo_path)
    out_dir.mkdir(parents=True, exist_ok=True)

    moved = _apply_cheap_states(out_dir, plan)
    outcome = _write_pages(repo, out_dir, plan, adjacency, target)
    target = outcome.target
    written = moved + outcome.written
    counts = replace(counts, corrected=outcome.corrected, unresolved=outcome.unresolved)

    removed = _prune_stale_pages(repo_path, valid_pages)
    for name in removed:
        print(f"LLM Wiki : pruned {name}")

    overview_path = out_dir / _OVERVIEW_FILENAME
    if written or removed or not overview_path.exists():
        target = _write_overview(overview_path, candidates, adjacency, target)
    if not written and not removed:
        print("LLM Wiki : nothing to regenerate (all pages fresh)")
    print(f"LLM Wiki : {counts.render()}")

    return WikiSummary(
        dry_run=False,
        page_count=len(list(out_dir.rglob("*.md"))) - (1 if overview_path.exists() else 0),
        candidates=candidates,
        adjacency=adjacency,
        target=target,
        written=written,
        removed=removed,
        counts=counts,
    )


def read_pages(repo_path: str, candidates: list[str]) -> dict[str, str]:
    """Read what documents each candidate file, keyed by source path.

    The module tier summarises these instead of re-reading source, which is what
    keeps it ~25 LLM calls rather than one per file. Prose files have no
    generated page, so they contribute themselves — already the shape this
    wants, and one paraphrase closer to what the author actually wrote.
    Truncated to the same budget a page prompt uses, so a long README cannot
    crowd the rest of a module out of the prompt.
    """
    repo = Path(repo_path)
    out_dir = llm_wiki_dir(repo_path)
    pages: dict[str, str] = {}
    for rel_path in candidates:
        source = repo / rel_path
        if is_prose(rel_path):
            if source.is_file():
                pages[rel_path] = _read_truncated(source)
            continue
        page = out_dir / page_path_for(rel_path)
        if page.is_file():
            # Body only: the module tier feeds these straight into a prompt, and a
            # header of hashes and timestamps is tokens spent on nothing it can use.
            pages[rel_path] = split_frontmatter(page.read_text(encoding="utf-8", errors="replace"))[1]
    return pages


def prune_legacy_vault_mirror(repo_path: str, vault_path: Path) -> list[str]:
    """Remove the flat per-file page mirror written by earlier 2brain versions.

    Until the module tier existed, every per-file page was copied into
    Projects/<repo>/Generated/ — hundreds of machine-oriented notes sitting in a
    human vault, which is exactly what the module tier replaced. Nothing writes
    there any more, so anything still present is legacy output to clear out.
    Files under Generated/Modules/ and Generated/Architecture/ are untouched.
    """
    generated = vault_path / "Projects" / repo_display_name(repo_path) / "Generated"
    if not generated.is_dir():
        return []
    removed = []
    for page in generated.glob("*.md"):
        page.unlink()
        removed.append(page.name)
    return sorted(removed)
