"""
The three layer commands that call an LLM: wiki, arch, and `all` (graph → wiki → arch).

Each resolves what to do, runs the generator, folds the result into the shared
tail (repo/layers.py), mirrors into the vault, then reports. Failures surface as
UserError; only the CLI entry point turns that into an exit.
"""

from __future__ import annotations

from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

from repo import arch as repo_arch
from repo import llm_wiki as repo_llm_wiki
from repo import modules as repo_modules
from repo import scope as repo_scope
from repo.graphify import graph_baseline_exists
from repo.hook import offer_hook
from repo.layers import rebuild_pinned, run_graph
from repo.options import RunOptions
from repo.state import arch_rate, baseline_changed_files, baseline_head, changed_files_since_commit
from repo.summary import print_summary, record
from repo.vault import repo_display_name
from shared import config
from shared.providers import LlmTarget
from shared.utils import UserError, now_iso


@dataclass(frozen=True)
class LayerTargets:
    """The LLM target each layer of an `all` run uses; each resolves its own preset."""

    graph: LlmTarget
    wiki: LlmTarget
    arch: LlmTarget


@contextmanager
def _layer_errors(*errors: type[Exception]) -> Iterator[None]:
    """Re-raise the listed errors (a generator's own failure modes) as a UserError."""
    try:
        yield
    except errors as exc:
        raise UserError(str(exc)) from exc


def _normalize_target_files(repo_path: str, files: list[str]) -> set[str]:
    """Resolve explicitly targeted wiki files to repo-relative paths, failing fast on bad input."""
    repo = Path(repo_path).resolve()
    normalized: set[str] = set()
    for raw in files:
        candidate = Path(raw)
        resolved = (candidate if candidate.is_absolute() else repo / candidate).resolve()
        try:
            rel = resolved.relative_to(repo)
        except ValueError as exc:
            raise UserError(f"targeted file is outside the repository: {raw}") from exc
        if not resolved.is_file():
            raise UserError(f"targeted file not found: {raw}")
        normalized.add(rel.as_posix())
    return normalized


def _resolve_changed(
    repo_path: str, *, target_files: list[str] | None, force_all: bool, baseline: str | None
) -> set[str] | None:
    """The seed files for a wiki run, or None for "consider every graph file".

    `baseline` pins the commit to diff against instead of reading it from the
    state file. `2brain all` needs this: its graph layer has already advanced the
    recorded baseline to HEAD by the time the wiki runs, so reading state here
    would report "nothing changed" and regenerate no pages at all. None means
    "read the state file"; "" means "pinned, and there was no baseline".
    """
    if target_files:
        changed = _normalize_target_files(repo_path, target_files)
        print(f"LLM Wiki : targeting {len(changed)} explicit file(s) + graph neighbors")
        return changed
    if force_all:
        return None
    if baseline is None:
        changed = baseline_changed_files(repo_path)
    else:
        changed = changed_files_since_commit(repo_path, baseline) if baseline else None
    if changed is None:
        print("LLM Wiki : no usable baseline — considering all graph files (hash cache still applies)")
    return changed


def _run_module_tier(
    repo_path: str, wiki: repo_llm_wiki.WikiSummary, options: RunOptions
) -> repo_modules.ModuleSummary | None:
    """Build the human-facing module notes from the per-file pages, or None when nothing was documented.

    It runs on every wiki run so its links stay in step with the file set.
    """
    if not wiki.candidates:
        return None
    with _layer_errors(FileNotFoundError, ValueError):
        return repo_modules.generate(
            repo_path,
            wiki.target,
            grouped=repo_modules.select_modules(wiki.candidates),
            adjacency=wiki.adjacency,
            page_texts=repo_llm_wiki.read_pages(repo_path, wiki.candidates),
            force_all=options.force_all,
            dry_run=options.dry_run,
        )


def _mirror_to_vault(mirror: Callable[[str, Path], Path], repo_path: str, *, label: str, explicit: bool) -> None:
    """Run a layer's mirror_to_vault, downgrading a missing source to a warning.

    When mirroring is auto-enabled a layer that produced no pages must not fail
    the whole run; only an explicit --mirror-vault turns that into an error.
    """
    try:
        destination = mirror(repo_path, config.VAULT_PATH)
    except FileNotFoundError as exc:
        if explicit:
            raise UserError(str(exc)) from exc
        print(f"{label}     : vault mirror skipped — {exc}")
        return
    print(f"{label}     : mirrored to {destination}")
    record(f"{label} → vault", str(destination))


def _mirror_wiki(repo_path: str, options: RunOptions) -> None:
    """Mirror the module tier into the vault, after clearing the legacy flat mirror.

    Per-file pages are machine-tier and deliberately stay out of the vault; only
    the module tier is mirrored. Older versions left a flat mirror behind, and
    clearing it lets the vault converge on the readable layout.
    """
    legacy = repo_llm_wiki.prune_legacy_vault_mirror(repo_path, config.VAULT_PATH)
    if legacy:
        print(f"LLM Wiki : cleared {len(legacy)} legacy per-file page(s) from the vault mirror")
    _mirror_to_vault(repo_modules.mirror_to_vault, repo_path, label="Wiki", explicit=options.mirror_explicit)


def _report_wiki(
    wiki: repo_llm_wiki.WikiSummary, modules: repo_modules.ModuleSummary | None, scope: repo_scope.Scope
) -> None:
    """Print and record what the wiki and module tiers did."""
    counts = f"{len(wiki.written)} written, {len(wiki.removed)} pruned"
    print(f"LLM Wiki : done ({counts}, {wiki.page_count} pages total)")
    record("Scope", scope.describe())
    record("LLM Wiki", f"{len(wiki.written)} written · {len(wiki.removed)} pruned · {wiki.page_count} pages")
    if modules is None:
        return
    print(
        f"Wiki     : done ({len(modules.written)} written, "
        f"{len(modules.removed)} pruned, {modules.module_count} modules)"
    )
    record(
        "Wiki",
        f"{len(modules.written)} written · {len(modules.removed)} pruned · {modules.module_count} modules",
    )


def run_wiki(
    repo_path: str,
    target: LlmTarget,
    options: RunOptions,
    *,
    scope: repo_scope.Scope,
    target_files: list[str] | None = None,
    baseline: str | None = None,
) -> None:
    """Generate/update the living wiki, then refresh index + context so pages are retrievable."""
    changed = _resolve_changed(
        repo_path, target_files=target_files, force_all=options.force_all, baseline=baseline
    )
    with _layer_errors(FileNotFoundError, ValueError):
        wiki = repo_llm_wiki.generate(
            repo_path,
            target,
            changed_files=changed,
            force_all=options.force_all,
            dry_run=options.dry_run,
            scope=scope,
        )
    modules = _run_module_tier(repo_path, wiki, options)

    if options.dry_run:
        return

    used = modules.target if modules else wiki.target
    rebuild_pinned(repo_path, used, mode="wiki", ai_target=options.ai_target)
    if options.mirror_vault:
        _mirror_wiki(repo_path, options)
    _report_wiki(wiki, modules, scope)


def _arch_timing_record(summary: repo_arch.ArchSummary) -> dict[str, object]:
    """The "arch" state-file record that lets the next run estimate its duration; empty if unmeasured."""
    if not (summary.file_count and summary.elapsed_seconds):
        return {}
    return {
        "arch": {
            "file_count": summary.file_count,
            "elapsed_seconds": summary.elapsed_seconds,
            "seconds_per_file": round(summary.elapsed_seconds / summary.file_count, 3),
            "recorded_at": now_iso(),
        }
    }


def run_arch(repo_path: str, target: LlmTarget, options: RunOptions) -> None:
    """Generate/update the architecture layer, then refresh index + context so pages are retrievable."""
    with _layer_errors(FileNotFoundError, ValueError, RuntimeError):
        summary = repo_arch.generate(
            repo_path,
            target,
            force_all=options.force_all,
            dry_run=options.dry_run,
            prior_rate=arch_rate(repo_path),
        )
    if options.dry_run:
        return

    rebuild_pinned(
        repo_path,
        target,
        mode="arch",
        ai_target=options.ai_target,
        extra_layers=_arch_timing_record(summary),
    )
    if options.mirror_vault:
        _mirror_to_vault(repo_arch.mirror_to_vault, repo_path, label="Arch", explicit=options.mirror_explicit)

    counts = f"{len(summary.written)} written, {len(summary.removed)} pruned"
    print(f"Arch     : done ({counts}, {summary.page_count} pages total)")
    record("Arch", f"{len(summary.written)} written · {len(summary.removed)} pruned · {summary.mode} analysis")


def _announce_layer(heading: str, target: LlmTarget) -> None:
    """Print a layer's divider and the provider/model it will run on."""
    print(heading)
    print(f"Provider : {target.provider}  |  Model: {target.model}")


def run_all(
    repo_path: str,
    targets: LayerTargets,
    options: RunOptions,
    *,
    scope: repo_scope.Scope,
) -> None:
    """Run every layer in order: graph → wiki → arch.

    Each layer runs on its own target (REPO_PRESET_GRAPH / _WIKI / _ARCH, or
    --preset for all three). The AI target is resolved once by the caller and
    reused, so a full run never prompts more than once.
    """
    # Captured before the graph layer moves it to HEAD — see _resolve_changed.
    prior_head = baseline_head(repo_path)
    incremental = not options.force_all and graph_baseline_exists(repo_path)

    _announce_layer("── 1/3 graph ───────────────────────────────────────────────", targets.graph)
    print(f"Graph    : {'incremental (baseline present)' if incremental else 'full extract'}")
    run_graph(repo_path, targets.graph, ai_target=options.ai_target, update=incremental)

    _announce_layer("── 2/3 wiki ────────────────────────────────────────────────", targets.wiki)
    run_wiki(repo_path, targets.wiki, options, scope=scope, baseline=prior_head)

    _announce_layer("── 3/3 arch ────────────────────────────────────────────────", targets.arch)
    run_arch(repo_path, targets.arch, options)

    offer_hook(repo_path)
    print_summary(f"2brain · {repo_display_name(repo_path)}")
