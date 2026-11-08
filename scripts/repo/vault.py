"""
Shared helpers for mirroring 2brain-generated Markdown into the Obsidian vault.

Both the module layer (repo/modules.py) and the architecture layer (repo/arch.py)
mirror their generated pages into vault/Projects/<repo-name>/Generated/...; this
module holds the logic they share: detecting whether a usable vault is present,
resolving a human-readable repo name, and copying + pruning a directory of
Markdown pages.
"""

from __future__ import annotations

import shutil
from pathlib import Path

from repo import git
from shared.config import FOLDERS


def vault_available(vault_path: Path) -> bool:
    """Return True when vault_path looks like a real, usable Obsidian vault.

    Mirroring is on by default (see _resolve_mirror_vault in repo.py), so this
    has to distinguish "a vault lives here" from "the bind mount exists but is
    empty". Two markers count: `.obsidian/` (Obsidian has opened it) or any of
    the standard 2brain folders (a vault scaffolded but not yet opened).
    """
    if not vault_path.is_dir():
        return False
    if (vault_path / ".obsidian").is_dir():
        return True
    return any((vault_path / folder).is_dir() for folder in FOLDERS)


def repo_display_name(repo_path: str) -> str:
    """Best-effort repository name: git origin basename, else directory name."""
    url = git.output(repo_path, ["remote", "get-url", "origin"])
    if url:
        name = url.rstrip("/").rsplit("/", 1)[-1].removesuffix(".git")
        if name:
            return name
    return Path(repo_path).resolve().name


def prune_markdown(directory: Path, keep: set[str]) -> list[str]:
    """Delete every *.md in directory whose name is not in keep; return the names removed."""
    removed = []
    for page in sorted(directory.glob("*.md")):
        if page.name not in keep:
            page.unlink()
            removed.append(page.name)
    return removed


def mirror_markdown_tree(source: Path, destination: Path) -> Path:
    """Copy every *.md from source into destination and prune stale destination pages.

    The destination becomes an exact reflection of the source's Markdown pages:
    files present in destination but no longer in source are removed. Returns the
    destination path.
    """
    destination.mkdir(parents=True, exist_ok=True)
    source_pages = {page.name for page in source.glob("*.md")}
    for page in source.glob("*.md"):
        shutil.copy2(page, destination / page.name)
    prune_markdown(destination, source_pages)
    return destination


def mirror_layer(source: Path, repo_path: str, vault_path: Path, subdir: str, label: str) -> Path:
    """Mirror one layer's generated pages into vault/Projects/<repo>/Generated/<subdir>/.

    `label` names the layer in the error raised when `source` holds no pages yet.
    Also scaffolds the project's Notes/ folder, which docs promise as the
    hand-written counterpart to Generated/ and which 2brain never writes into.
    """
    if not source.exists() or not any(source.glob("*.md")):
        raise FileNotFoundError(f"{label} not generated yet: {source}")
    project_root = vault_path / "Projects" / repo_display_name(repo_path)
    (project_root / "Notes").mkdir(parents=True, exist_ok=True)
    return mirror_markdown_tree(source, project_root / "Generated" / subdir)
