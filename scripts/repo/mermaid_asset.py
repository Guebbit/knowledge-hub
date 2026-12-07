"""
Mermaid, the diagram library the browser pages use, kept on disk so diagrams draw offline.

Same rules as Floorplan (CLAUDE.md "Third-party software"), scaled to what this is:
- PINNED: one exact version plus its SHA-384. A file with another hash is never kept.
- NOT VENDORED: fetched at run time into the per-user cache, never into git.
- NOT RUN BY US: nothing here executes Mermaid. It runs later, in the person's browser,
  on pages we wrote.

Where it ends up: `<OUT_DIR>/map/mermaid.min.js`, next to the map, already gitignored.
"""

from __future__ import annotations

import base64
import hashlib
import urllib.request
from pathlib import Path

from shared import config
from shared.utils import UserError

# The pinned release. Bump only together with a new hash, and say so in docs/graph-map.md.
MERMAID_VERSION = "11.4.1"

# Public download address of that exact version (jsDelivr is a free CDN for npm packages).
MERMAID_URL = f"https://cdn.jsdelivr.net/npm/mermaid@{MERMAID_VERSION}/dist/mermaid.min.js"

# SHA-384 of the file, base64: also the browser's integrity value for the online fallback.
# https://developer.mozilla.org/docs/Web/Security/Subresource_Integrity
MERMAID_SRI = "sha384-rbtjAdnIQE/aQJGEgXrVUlMibdfTSa4PQju4HDhN3sR2PmaKFzhEafuePsl9H/9I"

# Repo-relative path of the local copy the pages load first.
LOCAL_MERMAID = f"{config.MAP_DIR}/mermaid.min.js"

# Seconds the download may take before giving up.
_FETCH_TIMEOUT = 60


def _sri(data: bytes) -> str:
    """The integrity string (`sha384-<base64>`) of `data`."""
    return "sha384-" + base64.b64encode(hashlib.sha384(data).digest()).decode("ascii")


def cached_path(cache_root: Path) -> Path:
    """Cache location: one folder per version, so a bump never reuses an old file."""
    return cache_root / f"mermaid-{MERMAID_VERSION}" / "mermaid.min.js"


def _verified(path: Path) -> bytes | None:
    """The file's bytes when it exists and matches the pinned hash, else None."""
    if not path.is_file():
        return None
    data = path.read_bytes()
    return data if _sri(data) == MERMAID_SRI else None


def fetch_mermaid(cache_root: Path) -> Path:
    """Make sure the verified file is cached; return its path.

    A cached file with the wrong hash is replaced; a download with the wrong hash
    is refused and nothing is written.
    """
    target = cached_path(cache_root)
    if _verified(target) is not None:
        return target
    print(f"Mermaid  : fetching {MERMAID_VERSION} (pinned)")
    # urlopen: plain HTTPS GET. https://docs.python.org/3/library/urllib.request.html#urllib.request.urlopen
    with urllib.request.urlopen(MERMAID_URL, timeout=_FETCH_TIMEOUT) as response:  # noqa: S310 (fixed https URL)
        data = response.read()
    if _sri(data) != MERMAID_SRI:
        raise UserError(f"Mermaid download does not match the pinned hash; refusing to keep it ({MERMAID_URL})")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data)
    return target


def install_mermaid(cache_root: Path, repo: Path) -> None:
    """Copy the verified file next to the map, fetching it into the cache first when needed."""
    destination = repo / LOCAL_MERMAID
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(fetch_mermaid(cache_root).read_bytes())
