"""
`2brain map`: build the visual map of a repository with Floorplan.

Opt-in, never part of `all`: it fetches third-party code and writes a 2 MB page
nobody asked for by default. Everything it writes goes under <OUT_DIR>/map/.

Two container steps, run by the wrapper (the run step has no network):
- `map-fetch`: fetch and verify the pinned Floorplan into the host cache
- `map`: everything below, with the checkout read-only

Flow of `map`:
1. verify the pinned Floorplan checkout (repo/floorplan.py)
2. Floorplan's own scan reads the repo and says which files are code
3. we turn our module tier into architecture.json + descriptions (repo/graph_map.py)
4. Floorplan's build writes index.html
5. print where it is; no server is started
"""

from __future__ import annotations

import json
import os
import re
import time
from pathlib import Path

from repo import graph_map, llm_wiki, modules, scope
from repo.floorplan import FLOORPLAN_SHA, fetch_floorplan, pinned_scripts, run_script
from repo.graph_data import Graph, load_model
from repo.vault import repo_display_name
from shared import config
from shared.utils import UserError

# Keeps the map folder out of the repo's git status.
_MAP_GITIGNORE = "# 2brain map: regenerated on demand, never committed.\n*\n"

# Scan result, relative to the map dir (the path Floorplan expects).
_SCAN_SUBPATH = Path(".cache/scan.json")

# Where our descriptions go, relative to the map dir (Floorplan reads descriptions/*.json).
_DESCRIPTIONS_SUBPATH = Path("descriptions/2brain.json")

# The line Floorplan's build prints about file assignment.
_ASSIGNMENT_LINE = re.compile(r"^ASSIGNMENT .*$", re.MULTILINE)

# Env var the wrapper sets to the repo's path on the HOST, so the printed URL opens there.
_HOST_REPO_ENV = "REPO_HOST_PATH"


def _write_json(path: Path, document: dict[str, object]) -> None:
    """Write a JSON document, creating its folder."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")


def _code_files(scan_json: Path) -> set[str]:
    """Paths Floorplan's scan classed as code."""
    scan = json.loads(scan_json.read_text(encoding="utf-8"))
    return {f["path"] for f in scan.get("files", []) if f.get("category") == "code"}


def _module_summaries(repo_path: str, grouped: dict[str, list[str]]) -> dict[str, str]:
    """Module directory → the purpose line of its note, for modules that have one."""
    repo_name = repo_display_name(repo_path)
    notes = modules.modules_dir(repo_path)
    summaries: dict[str, str] = {}
    for module in grouped:
        note = notes / modules.page_name_for(module, repo_name)
        if note.is_file():
            summaries[module] = modules.file_purpose(note.read_text(encoding="utf-8", errors="replace"))
    return summaries


def _file_purposes(repo_path: str, candidates: list[str]) -> dict[str, str]:
    """File path → the purpose line of its wiki page, for files that have a page."""
    return {path: modules.file_purpose(text) for path, text in llm_wiki.read_pages(repo_path, candidates).items()}


def _graph_or_error(repo_path: str) -> Graph:
    """The typed graph, or a UserError saying how to build it."""
    graph = load_model(Path(repo_path) / config.GRAPH_JSON)
    if graph is None:
        raise UserError("graph not found or unreadable — run '2brain graph <repo>' first")
    return graph


def _host_url(repo_path: str, index: Path, repo: Path) -> tuple[str, str]:
    """(host path, file:// URL) of the generated page, as seen from the host."""
    host_repo = Path(os.environ.get(_HOST_REPO_ENV, repo_path))
    host_index = host_repo / index.relative_to(repo)
    return str(host_index), host_index.as_uri()


def run_map_fetch() -> int:
    """FETCH STEP of `2brain map`: put the verified pinned Floorplan in the cache; return the exit code."""
    checkout = fetch_floorplan(Path(config.FLOORPLAN_CACHE_DIR))
    print(f"Map      : Floorplan {FLOORPLAN_SHA[:8]} verified in {checkout}")
    return 0


def run_map(repo_path: str) -> int:
    """Build `<repo>/.2brain/map/index.html`; return the exit code."""
    repo = Path(repo_path)
    graph = _graph_or_error(repo_path)
    out_dir = repo / config.MAP_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / ".gitignore").write_text(_MAP_GITIGNORE, encoding="utf-8")
    started = time.monotonic()

    scripts = pinned_scripts(Path(config.FLOORPLAN_CACHE_DIR))
    environ = dict(os.environ)
    run_script(scripts, "scan.mjs", repo=repo, out_dir=out_dir, args=["--out", str(out_dir / _SCAN_SUBPATH)], environ=environ)
    code_files = _code_files(out_dir / _SCAN_SUBPATH)

    try:
        candidates = llm_wiki.documentable_files(repo_path, scope.load(repo_path))
    except (FileNotFoundError, ValueError) as exc:
        raise UserError(str(exc)) from exc
    grouped = modules.select_modules(candidates)
    architecture = graph_map.to_architecture(
        repo_display_name(repo_path), grouped, _module_summaries(repo_path, grouped), graph, code_files
    )
    _write_json(out_dir / "architecture.json", architecture)
    _write_json(out_dir / _DESCRIPTIONS_SUBPATH, graph_map.to_descriptions(_file_purposes(repo_path, candidates), code_files))

    report = run_script(scripts, "build.mjs", repo=repo, out_dir=out_dir, args=["--out", str(out_dir), "--no-claude-md"], environ=environ)
    index = out_dir / "index.html"
    host_path, url = _host_url(repo_path, index, repo)
    assignment = _ASSIGNMENT_LINE.search(report)
    print(f"Map      : Floorplan {FLOORPLAN_SHA[:8]}, {len(code_files)} code files, {time.monotonic() - started:.1f}s")
    if assignment:
        print(f"Map      : {assignment.group(0)}")
    print(f"Map      : {host_path}")
    print(f"Map      : {url}")
    return 0
