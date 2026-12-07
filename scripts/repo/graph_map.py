"""
Turn our module tier into the two files Floorplan's builder reads.

Floorplan scans the repo itself (imports, symbols). What it cannot know is
which directories form a module and what each does. Our module tier and wiki
pages already hold that, so this module emits only:

- `architecture.json` — one node per module, claimed by directory glob
- `descriptions/*.json` — one sentence per file, from its wiki page

Nothing is invented. A module or file with no summary gets none, and Floorplan
falls back to its own generated names for it.

Pure: no file, git or process I/O. See docs/graph-map.md for the field mapping.
"""

from __future__ import annotations

import re

from repo.graph_data import Graph

# Floorplan's schema marker for architecture.json.
_SCHEMA = "floorplan/architecture@1"

# Node ids may only use these characters; anything else becomes "_".
_ID_UNSAFE = re.compile(r"[^A-Za-z0-9_.\-]")

# "unassigned" is reserved by Floorplan for files no node claims.
_RESERVED_IDS = frozenset({"unassigned"})

# Id and label of the node that catches files no deeper module claims.
_ROOT_ID = "root"
_ROOT_LABEL = "Repository root"

# Top-level directories that hold tests; mirrors the module tier's own rule.
_TEST_DIR_NAMES = frozenset({"tests", "test", "__tests__"})

# graphify relations drawn as extra edges. Floorplan recomputes imports from
# source, so only call-like relations add something. Fuzzy relations
# (references, semantically_similar_to, ...) are left out on purpose: they
# would draw confident arrows from guesses.
_EDGE_RELATIONS = frozenset({"calls", "indirect_call"})

# Cap on extra edges, so a call-heavy graph cannot bury the map.
_MAX_EDGES = 500

# Longest summary kept; Floorplan shows these on small cards.
_MAX_SUMMARY_CHARS = 200

# End of the first sentence: punctuation followed by space or end of text.
_SENTENCE_END = re.compile(r"[.!?](?:\s|$)")


# Inline Markdown that Floorplan would show literally: backticks and bold markers.
_MARKDOWN_NOISE = re.compile(r"`|\*\*")


def first_sentence(text: str) -> str:
    """The first sentence of `text`, plain, cut at `_MAX_SUMMARY_CHARS`; "" for empty input."""
    flat = " ".join(_MARKDOWN_NOISE.sub("", text).split())
    match = _SENTENCE_END.search(flat)
    sentence = flat[: match.start() + 1] if match else flat
    if len(sentence) > _MAX_SUMMARY_CHARS:
        return sentence[: _MAX_SUMMARY_CHARS - 1].rstrip() + "…"
    return sentence


def _is_test_tree(module: str) -> bool:
    """True for a module rooted in a top-level tests directory."""
    return bool(module) and module.split("/", 1)[0] in _TEST_DIR_NAMES


def _nearest_kept_ancestor(module: str, kept: set[str]) -> str | None:
    """The closest enclosing module that has a node, or None for a top-level one."""
    parent = module.rpartition("/")[0]
    while parent:
        if parent in kept:
            return parent
        parent = parent.rpartition("/")[0]
    return None


def _node_ids(modules: list[str]) -> dict[str, str]:
    """Module directory → unique, schema-legal node id.

    Slashes become dots (the convention in Floorplan's schema). Characters the
    schema forbids become underscores, which can make two modules collide, so a
    numeric suffix keeps ids unique.
    """
    ids: dict[str, str] = {}
    used: set[str] = set()
    for module in sorted(modules):
        base = _ROOT_ID if module == "" else _ID_UNSAFE.sub("_", module.replace("/", "."))
        candidate = base
        counter = 2
        while candidate in used or candidate in _RESERVED_IDS or (module != "" and candidate == _ROOT_ID):
            candidate = f"{base}_{counter}"
            counter += 1
        used.add(candidate)
        ids[module] = candidate
    return ids


def _kept_modules(grouped: dict[str, list[str]], code_files: set[str]) -> list[str]:
    """Modules that own at least one file Floorplan will actually map."""
    return sorted(module for module, members in grouped.items() if any(m in code_files for m in members))


def _node(module: str, ids: dict[str, str], kept: set[str], summaries: dict[str, str]) -> dict[str, object]:
    """One architecture node for a module."""
    if module == "":
        return {"id": ids[module], "label": _ROOT_LABEL, "kind": "library", "paths": ["**"]}
    node: dict[str, object] = {
        "id": ids[module],
        "label": module.rpartition("/")[2],
        "kind": "test" if _is_test_tree(module) else "library",
        # A path with no wildcard also matches as a directory (schema.md, Glob syntax).
        "paths": [module],
    }
    parent = _nearest_kept_ancestor(module, kept)
    if parent is not None:
        node["parent"] = ids[parent]
    summary = first_sentence(summaries.get(module, ""))
    if summary:
        node["summary"] = summary
    return node


def _file_edges(graph: Graph | None, code_files: set[str]) -> list[dict[str, str]]:
    """Call-like graphify edges between two different mapped files, de-duplicated."""
    if graph is None:
        return []
    seen: set[tuple[str, str]] = set()
    for edge in graph.edges:
        if edge.relation not in _EDGE_RELATIONS:
            continue
        pair = (graph.nodes[edge.source].path, graph.nodes[edge.target].path)
        if pair[0] != pair[1] and pair[0] in code_files and pair[1] in code_files:
            seen.add(pair)
    return [{"from": a, "to": b, "kind": "call", "label": "calls"} for a, b in sorted(seen)[:_MAX_EDGES]]


def to_architecture(
    project: str,
    grouped: dict[str, list[str]],
    summaries: dict[str, str],
    graph: Graph | None,
    code_files: set[str],
) -> dict[str, object]:
    """The architecture.json document.

    `grouped` is the module tier's directory → files map. `code_files` is what
    Floorplan's own scan counted as code: modules with none are left out
    rather than drawn empty, and edges to anything else would make its builder
    reject the file.
    """
    modules = _kept_modules(grouped, code_files)
    ids = _node_ids(modules)
    kept = set(modules)
    return {
        "$schema": _SCHEMA,
        "project": {"name": project},
        "nodes": [_node(module, ids, kept, summaries) for module in modules],
        "edges": _file_edges(graph, code_files),
    }


def to_descriptions(purposes: dict[str, str], code_files: set[str]) -> dict[str, object]:
    """The descriptions document: one sentence per mapped file that has a wiki page.

    Only `description` is written. Floorplan keeps its own generated name for a
    file whose entry has no `name`. Files with no purpose get no entry at all,
    never a blank one.
    """
    files = {}
    for path in sorted(purposes):
        sentence = first_sentence(purposes[path])
        if sentence and path in code_files:
            files[path] = {"description": sentence}
    return {"files": files}


def with_repo_name(scan: dict[str, object], mount_name: str, real_name: str) -> dict[str, object]:
    """A copy of Floorplan's scan with the container mount name replaced by the real repo name.

    Floorplan names a repository after its FOLDER, and the container mounts every
    repo at the same generic folder (`/target-repo`), so its panel would call every
    project "target-repo". Renaming the scan between its two steps fixes the label
    without touching the mount: the mount layout is what keeps the repo read-only,
    so it stays exactly as it was audited.
    """
    named = dict(scan)
    if named.get("rootName") == mount_name:
        named["rootName"] = real_name
    repos = scan.get("repos")
    if isinstance(repos, list):
        named["repos"] = [
            {**repo, "name": real_name} if isinstance(repo, dict) and repo.get("name") == mount_name else repo
            for repo in repos
        ]
    return named
