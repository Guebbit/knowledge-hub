"""
The run-state file (<repo>/.2brain/.2brain-state.json) and the git baseline it pins.

The file records which commit the graph was built at, so `2brain check` and the
post-commit hook can tell how far the repo has drifted since. Everything that
reads or writes it, or asks git "what changed since then", lives here.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from repo import git
from shared import config
from shared.config import GENERATED_DIR_PREFIXES, GENERATED_FILES
from shared.utils import UserError, now_iso

# State file location, relative to the target repo root.
STATE_FILE_SUBPATH = Path(config.OUT_DIR) / config.STATE_FILE

# git pathspecs that exclude 2brain's own generated output from staleness diffs,
# derived from the shared generated-path definitions in config.
STALE_EXCLUDES = [
    *(f":(exclude){prefix}**" for prefix in GENERATED_DIR_PREFIXES),
    *(f":(exclude){name}" for name in GENERATED_FILES),
]

# `git status --porcelain` prefixes each path with "XY " — two status letters and a space.
_PORCELAIN_STATUS_PREFIX_LENGTH = 3

# How many changed paths `check` lists before collapsing the rest into "...".
_CHECK_PREVIEW_LIMIT = 10


def state_file(repo_path: str) -> Path:
    """Where the state file lives for this repo."""
    return Path(repo_path) / STATE_FILE_SUBPATH


def resolve_threshold() -> int:
    """Changed-file count at which the graph counts as stale (REPO_STALE_THRESHOLD, default 5)."""
    try:
        return max(0, int(os.getenv("REPO_STALE_THRESHOLD", "5")))
    except ValueError:
        return 5


def write_state(repo_path: str, *, pipeline: dict[str, object], head: str | None = None) -> None:
    """Record the run's layer results, pinning `head` to the graph baseline.

    `head` is the *graph* baseline and may only advance when graphify itself
    runs — otherwise --check reports a stale graph as fresh. The rest of the
    payload describes the layers as they were last built, which is a different
    question: the wiki and arch layers rebuild the index without touching the
    graph, so passing the prior head lets them refresh their own record without
    moving the baseline.
    """
    if not git.in_repo(repo_path):
        print("Stale    : skipped state write (not a git repository)")
        return

    head = head or git.resolve_head(repo_path)
    if not head:
        print("Stale    : skipped state write (cannot resolve HEAD)")
        return

    state = {
        "generated_at": now_iso(),
        "head": head,
        "threshold": resolve_threshold(),
        "layers": pipeline,
    }
    path = state_file(repo_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(state, indent=2) + "\n")
    print(f"Stale    : state updated in {path}")


def load_state(repo_path: str) -> dict[str, object] | None:
    """The parsed state file, or None when it is missing, unparseable, or not an object.

    Silent on purpose: callers decide how loud a missing baseline should be.
    """
    path = state_file(repo_path)
    if not path.exists():
        return None
    try:
        state = json.loads(path.read_text())
    except json.JSONDecodeError:
        return None
    return state if isinstance(state, dict) else None


def read_state(repo_path: str) -> dict[str, object] | None:
    """load_state, but telling the user about a missing file and dying on a corrupt one."""
    state = load_state(repo_path)
    if state is not None:
        return state
    if not state_file(repo_path).exists():
        print("Stale    : state not found — run '2brain graph <repo>' first")
        return None
    raise UserError(f"invalid state file: {state_file(repo_path)}")


def refresh_state_layers(repo_path: str, *, pipeline: dict[str, object], head: str) -> None:
    """Update the recorded layer results without advancing the graph baseline.

    For layers that rebuild the index but not the graph (wiki, arch). Silently
    does nothing when `head` is empty — a run that never got a baseline has
    nothing to preserve, and inventing one here would move the baseline to
    HEAD, which is exactly what must not happen.
    """
    if head:
        write_state(repo_path, pipeline=pipeline, head=head)


def baseline_head(repo_path: str) -> str:
    """The recorded baseline commit, read without the 'state not found' chatter.

    `2brain all` has to capture the baseline *before* the graph layer overwrites
    it, at a point where a missing state file is the normal first-run case and
    not worth warning about.
    """
    state = load_state(repo_path) or {}
    return str(state.get("head", "")).strip()


def arch_rate(repo_path: str) -> float | None:
    """Seconds-per-file recorded from the last completed arch run, or None on a first run."""
    layers = (load_state(repo_path) or {}).get("layers")
    arch_layer = layers.get("arch") if isinstance(layers, dict) else None
    rate = arch_layer.get("seconds_per_file") if isinstance(arch_layer, dict) else None
    return float(rate) if isinstance(rate, (int, float)) and rate > 0 else None


def is_generated_path(path: str) -> bool:
    """True for paths 2brain itself writes — they never count as the repo changing."""
    return path.startswith(GENERATED_DIR_PREFIXES) or path in GENERATED_FILES


def parse_porcelain_z(stdout: str) -> set[str]:
    """Paths named by `git status --porcelain -z` output.

    A rename/copy entry is `XY new\0old\0`. Keep `new`, skip the `old` field —
    it is a bare path with no status prefix and must not be parsed as an entry.
    """
    paths: set[str] = set()
    entries = iter(stdout.split("\0"))
    for entry in entries:
        if not entry:
            continue
        if entry[0] in {"R", "C"}:
            next(entries, None)
        path = entry[_PORCELAIN_STATUS_PREFIX_LENGTH:]
        if path:
            paths.add(path)
    return paths


def changed_files_since(repo_path: str, base_commit: str) -> set[str]:
    """Non-generated files changed between base_commit and the working tree."""
    changed: set[str] = set()
    diff_out = git.output(repo_path, ["diff", "--name-only", f"{base_commit}..HEAD", "--", *STALE_EXCLUDES])
    if diff_out:
        changed.update(p for p in diff_out.splitlines() if p and not is_generated_path(p))

    status = git.capture(
        repo_path,
        ["status", "--porcelain", "-z", "--untracked-files=normal", "--", *STALE_EXCLUDES],
    )
    if status.returncode == 0 and status.stdout:
        changed.update(p for p in parse_porcelain_z(status.stdout) if not is_generated_path(p))
    return changed


def changed_files_since_commit(repo_path: str, base_commit: str) -> set[str] | None:
    """Files changed since base_commit, or None when the commit is unusable here."""
    if not base_commit or not git.in_repo(repo_path):
        return None
    if git.capture(repo_path, ["cat-file", "-e", f"{base_commit}^{{commit}}"]).returncode != 0:
        return None
    return changed_files_since(repo_path, base_commit)


def baseline_changed_files(repo_path: str) -> set[str] | None:
    """Files changed since the state-file baseline, or None if no usable baseline exists."""
    if not git.in_repo(repo_path):
        return None
    state = read_state(repo_path)
    if not state:
        return None
    return changed_files_since_commit(repo_path, str(state.get("head", "")).strip())


def check(repo_path: str) -> int:
    """Print the staleness verdict; exit code 0 fresh, 1 no baseline, 2 stale."""
    if not git.in_repo(repo_path):
        raise UserError("--check requires a git repository")

    state = read_state(repo_path)
    if not state:
        return 1

    base_commit = str(state.get("head", "")).strip()
    if not base_commit:
        raise UserError("state file missing 'head' commit")
    if git.capture(repo_path, ["cat-file", "-e", f"{base_commit}^{{commit}}"]).returncode != 0:
        raise UserError(f"baseline commit not found: {base_commit}")

    threshold = resolve_threshold()
    changed = changed_files_since(repo_path, base_commit)
    changed_count = len(changed)
    stale = threshold > 0 and changed_count >= threshold
    status = "STALE" if stale else "fresh"
    print(f"Stale    : {status} ({changed_count} changed files, threshold={threshold})")
    if changed_count > 0:
        preview = ", ".join(sorted(changed)[:_CHECK_PREVIEW_LIMIT])
        if changed_count > _CHECK_PREVIEW_LIMIT:
            preview += ", ..."
        print(f"Changed  : {preview}")
    return 2 if stale else 0
