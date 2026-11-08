"""
Fetch and run Floorplan (https://github.com/haydenschmitty/floorplan, MIT).

This is third-party code that we execute, so every step is defensive:

- PINNED: one full 40-char commit SHA. A commit id is content-addressed, so
  checking `git rev-parse HEAD` against the pin proves the code is the code we
  audited (docs/graph-map.md). Anything else aborts before node runs.
- NOT VENDORED: fetched at generate time into a cache dir; nothing is copied
  into this repo.
- CONFINED: node runs with its permission model on. It may read the repo and
  the checkout, write only the map output dir, and nothing else on disk.
  Network access is not restricted by node, but the audited scripts import no
  network module.
- SCRUBBED ENV: no API keys or tokens reach the child process.

Which scripts run: scan.mjs and build.mjs. Both are plain Node, need no AI.
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

from repo import git
from shared.utils import UserError

# Upstream repository, fetched over HTTPS.
FLOORPLAN_URL = "https://github.com/haydenschmitty/floorplan"

# The audited release (0.6.3). Full SHA on purpose: abbreviations are not an
# integrity check. Bump only together with a fresh audit in docs/graph-map.md.
FLOORPLAN_SHA = "70be3f40f9c2e061290b76027f180d9ff892edd6"

# Where the scripts live inside the checkout.
_SCRIPTS_SUBPATH = Path("skills/floorplan/scripts")

# Seconds one node step may run before it is killed.
_NODE_TIMEOUT = 600

# Environment names the child may see. Everything else (API keys, tokens,
# CODEX_* markers) is dropped.
_ALLOWED_ENV = ("PATH", "HOME", "LANG", "LC_ALL", "TMPDIR")


def _git_step(checkout: Path, args: list[str], *, action: str) -> str:
    """Run one git command in the checkout; a UserError naming `action` when it fails."""
    result = git.capture(str(checkout), args)
    if result.returncode != 0:
        raise UserError(f"could not {action}: {result.stderr.strip() or 'git failed'}")
    return result.stdout.strip()


def _checkout_is_pinned(checkout: Path) -> bool:
    """True when the checkout is at the pinned SHA with no local changes."""
    if not (checkout / ".git").is_dir():
        return False
    head = git.output(str(checkout), ["rev-parse", "HEAD"])
    dirty = git.output(str(checkout), ["status", "--porcelain"])
    return head == FLOORPLAN_SHA and dirty == ""


def _fetch_pinned(checkout: Path) -> None:
    """Create `checkout` holding exactly the pinned commit, or raise.

    git init + fetch <sha> + checkout: the three steps that fetch a single
    commit without cloning history.
    https://git-scm.com/docs/git-fetch (fetch by object name; --depth 1 = that commit only)
    """
    shutil.rmtree(checkout, ignore_errors=True)
    checkout.mkdir(parents=True)
    _git_step(checkout, ["init", "--quiet"], action="initialise the Floorplan cache")
    _git_step(checkout, ["fetch", "--quiet", "--depth", "1", FLOORPLAN_URL, FLOORPLAN_SHA], action="fetch Floorplan")
    # --detach: no branch; FETCH_HEAD is the commit just fetched.
    _git_step(checkout, ["checkout", "--quiet", "--detach", "FETCH_HEAD"], action="check out Floorplan")
    head = _git_step(checkout, ["rev-parse", "HEAD"], action="verify the Floorplan checkout")
    if head != FLOORPLAN_SHA:
        shutil.rmtree(checkout, ignore_errors=True)
        raise UserError(f"Floorplan checkout is {head}, expected the pinned {FLOORPLAN_SHA}; refusing to run it")


def ensure_floorplan(checkout: Path) -> Path:
    """The scripts directory of a verified, pinned Floorplan checkout, fetching it if needed."""
    if not _checkout_is_pinned(checkout):
        print(f"Map      : fetching Floorplan {FLOORPLAN_SHA[:8]} (pinned)")
        _fetch_pinned(checkout)
    return checkout / _SCRIPTS_SUBPATH


def _child_env(environ: dict[str, str]) -> dict[str, str]:
    """The allow-listed subset of `environ` the node process gets."""
    return {name: environ[name] for name in _ALLOWED_ENV if name in environ}


def _node_command(script: Path, repo: Path, checkout: Path, out_dir: Path, args: list[str]) -> list[str]:
    """The node argv for one Floorplan script, confined by node's permission model.

    node --permission: deny everything not granted below (Node 22.13+).
      --allow-fs-read=<dir>   may read the repo and the Floorplan checkout
      --allow-fs-write=<dir>  may write the map output dir only
      --allow-child-process   needed: Floorplan runs read-only `git ls-files` etc.
    https://nodejs.org/docs/latest-v22.x/api/permissions.html
    """
    return [
        "node",
        "--permission",
        f"--allow-fs-read={repo}",
        f"--allow-fs-read={checkout}",
        f"--allow-fs-write={out_dir}",
        "--allow-child-process",
        str(script),
        *args,
    ]


def run_script(
    scripts: Path, name: str, *, repo: Path, out_dir: Path, args: list[str], environ: dict[str, str]
) -> str:
    """Run one Floorplan script and return its stdout; UserError on failure.

    subprocess.run: capture_output collects the output, text decodes it,
    timeout kills a hung run, cwd keeps relative paths inside the repo.
    https://docs.python.org/3/library/subprocess.html#subprocess.run
    """
    checkout = scripts.parents[2]
    command = _node_command(scripts / name, repo, checkout, out_dir, [str(repo), *args])
    try:
        result = subprocess.run(
            command,
            cwd=repo,
            env=_child_env(environ),
            capture_output=True,
            text=True,
            timeout=_NODE_TIMEOUT,
        )
    except FileNotFoundError as exc:
        raise UserError("node is not installed; run `2brain map` through the container") from exc
    except subprocess.TimeoutExpired as exc:
        raise UserError(f"Floorplan {name} timed out after {_NODE_TIMEOUT}s") from exc
    if result.returncode != 0:
        raise UserError(f"Floorplan {name} failed:\n{(result.stderr or result.stdout).strip()}")
    return result.stdout
