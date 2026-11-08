"""
The graph-side layers and the shared tail every layer ends with.

`build_layers` folds whatever artifacts exist into the memory report, semantic
index, repo context and AI-target files, all stamped with one commit. The `run_*`
functions here are the commands that end in it: graph, reindex, remember, query.
The wiki and arch commands (repo/commands.py) reuse the same tail.
"""

from __future__ import annotations

from pathlib import Path

from repo import git
from repo import index as repo_index
from repo import injection as repo_injection
from repo import memory as repo_memory
from repo.execution import generate as execution_generate
from repo.graphify import run_graphify
from repo.state import baseline_head, refresh_state_layers, write_state
from shared import config
from shared.providers import LlmTarget
from shared.utils import UserError

# Artifacts that must exist before the index can be built.
_REQUIRED_PIPELINE_ARTIFACTS = (Path(config.OUT_DIR) / "EXECUTION.md",)

# Characters of each match `query` prints before cutting it with "...".
_QUERY_EXCERPT_LENGTH = 320

# Where the pipeline's own artifacts live, relative to the repo root.
_OUT = Path(config.OUT_DIR)


def require_pipeline_artifacts(repo_path: str) -> None:
    """Raise unless the artifacts the index is built from exist."""
    repo = Path(repo_path)
    for rel in _REQUIRED_PIPELINE_ARTIFACTS:
        path = repo / rel
        if not path.exists():
            raise UserError(f"required artifact missing: {path}")


def _print_build_report(
    memory_report: object, index_meta: dict[str, object], context_path: object, injected: list[str], ai_target: str
) -> None:
    """Print one line per artifact the build wrote, plus why injection was skipped when it was."""
    print(f"Memory   : {memory_report}")
    print(f"Index    : {index_meta['index_path']}  (chunks={index_meta['chunk_count']})")
    print(f"Context  : {context_path}")
    for path in injected:
        print(f"Inject   : {path}")
    if not injected:
        # Empty means either target=neutral, or every managed block already
        # matched byte-for-byte. Saying "neutral" for the second case reads as a
        # misconfiguration when it is just an idempotent re-run.
        reason = "neutral target selected" if ai_target == "neutral" else "all managed blocks already current"
        print(f"Inject   : skipped ({reason})")


def _layer_records(
    index_meta: dict[str, object], synced_entries: object, injected: list[str], runtime: dict[str, str], ai_target: str
) -> dict[str, object]:
    """The per-layer record written into the state file for this build."""
    return {
        "execution": {
            "artifact": str(_OUT / "EXECUTION.md"),
        },
        "memory": {
            "artifact": str(_OUT / "repo-memory.json"),
            "report": str(_OUT / "REPO_MEMORY.md"),
            "synced_entries": synced_entries,
            "count": index_meta["memory_count"],
            "digest": index_meta["memory_digest"],
        },
        "index": {
            "artifact": str(_OUT / "repo-index.json"),
            "revision": index_meta["revision"],
            "chunk_count": index_meta["chunk_count"],
            "artifact_count": index_meta["artifact_count"],
            "artifact_digest": index_meta["artifact_digest"],
        },
        "context": {
            "artifact": str(_OUT / "REPO_CONTEXT.md"),
            "injected": injected,
            "ai_target": ai_target,
            "provider": runtime["provider"],
            "model": runtime["model"],
            "mode": runtime["mode"],
        },
    }


def build_layers(repo_path: str, target: LlmTarget, *, mode: str, ai_target: str, head: str) -> dict[str, object]:
    """Build the memory/index/context/injection layers, all stamped with the same `head`.

    `head` is always the caller's — never resolved here — so the graph run, the
    wiki run and the arch run that follow it all stamp the same commit even when
    real time (and possibly new commits) passes between them.
    """
    require_pipeline_artifacts(repo_path)

    memory_report = repo_memory.write_memory_report(repo_path)
    runtime = {"provider": target.provider, "model": target.model, "mode": mode, "head": head}

    index_meta = repo_index.build_index(repo_path, runtime_metadata=runtime)
    synced_entries = repo_memory.sync_entries(
        repo_path,
        head=head,
        index_revision=str(index_meta["revision"]),
    )

    context_path = repo_injection.write_repo_context(
        repo_path,
        provider=target.provider,
        model=target.model,
        index_revision=str(index_meta["revision"]),
        index_chunks=int(index_meta["chunk_count"]),
        memory_count=int(index_meta["memory_count"]),
        head=head,
    )
    injected = repo_injection.inject_for_target(repo_path, ai_target=ai_target, head=head)

    _print_build_report(memory_report, index_meta, context_path, injected, ai_target)
    return _layer_records(index_meta, synced_entries, injected, runtime, ai_target)


def rebuild_pinned(
    repo_path: str,
    target: LlmTarget,
    *,
    mode: str,
    ai_target: str,
    extra_layers: dict[str, object] | None = None,
) -> None:
    """Rebuild the shared tail for a layer that does not touch the graph (wiki, arch).

    Folds the layer's pages into the semantic index and canonical context, stamped
    with the current graph baseline (not a freshly-resolved HEAD, which may have
    moved since graphify ran). The graph baseline itself must only move when
    graphify runs, so the head stays pinned; the layer records do get refreshed
    since this call just rebuilt the index. `extra_layers` adds the caller's own
    record (arch's timing) to what gets written.
    """
    pinned_head = baseline_head(repo_path)
    layers = build_layers(repo_path, target, mode=mode, ai_target=ai_target, head=pinned_head)
    layers.update(extra_layers or {})
    refresh_state_layers(repo_path, pipeline=layers, head=pinned_head)


def rebuild_at_head(
    repo_path: str, target: LlmTarget, *, mode: str, ai_target: str, head: str | None = None
) -> None:
    """Rebuild the shared tail and advance the baseline to `head` (default: HEAD now).

    For layers that own the baseline: graph, reindex and remember. Graph passes
    the head it resolved *before* graphify ran.
    """
    head = git.resolve_head(repo_path) if head is None else head
    layers = build_layers(repo_path, target, mode=mode, ai_target=ai_target, head=head)
    write_state(repo_path, pipeline=layers, head=head)


def run_graph(repo_path: str, target: LlmTarget, *, ai_target: str, update: bool) -> None:
    """Run the graph layer: graphify + execution + memory + index + AI injection.

    HEAD is resolved once here, before graphify runs, and threaded through to
    every artifact this run touches — see build_layers.
    """
    head = git.resolve_head(repo_path)
    run_graphify(repo_path, target.provider, target.model, update=update)
    execution_generate(repo_path)
    rebuild_at_head(repo_path, target, mode="update" if update else "extract", ai_target=ai_target, head=head)


def run_reindex(repo_path: str, target: LlmTarget, *, ai_target: str) -> None:
    """Rebuild EXECUTION.md, the semantic index, context, and AI injection from existing artifacts.

    EXECUTION.md is deterministic and free (pure stdlib, no graphify/LLM call),
    so it is regenerated here too — otherwise validating an EXECUTION.md fix
    would require a full `2brain graph` run.
    """
    require_pipeline_artifacts(repo_path)
    execution_generate(repo_path)
    rebuild_at_head(repo_path, target, mode="reindex", ai_target=ai_target)


def run_remember(
    repo_path: str, target: LlmTarget, *, ai_target: str, text: str, kind: str, source: str
) -> None:
    """Persist one memory entry, then rebuild the layers so it is retrievable."""
    require_pipeline_artifacts(repo_path)
    try:
        existing_revision = str(repo_index.load_index(repo_path).get("revision") or "")
    except (FileNotFoundError, ValueError):
        existing_revision = ""
    entry = repo_memory.add_entry(
        repo_path,
        text=text,
        kind=kind,
        source=source,
        head=git.resolve_head(repo_path),
        index_revision=existing_revision,
    )
    print(f"Memory   : stored [{entry['kind']}] {entry['text']}")
    rebuild_at_head(repo_path, target, mode="memory-update", ai_target=ai_target)


def _print_query_match(position: int, item: dict[str, object]) -> None:
    """Print one query result: its rank, kind, source, score and a one-line excerpt."""
    text = str(item.get("text") or "").replace("\n", " ").strip()
    excerpt = text[:_QUERY_EXCERPT_LENGTH] + ("..." if len(text) > _QUERY_EXCERPT_LENGTH else "")
    print(f"{position}. [{item.get('kind')}] {item.get('source')} (score={item.get('score')})")
    print(f"   {excerpt}")


def run_query(repo_path: str, query_text: str, top_k: int) -> None:
    """Print the top semantic matches for a question."""
    try:
        results = repo_index.semantic_query(repo_path, text=query_text, top_k=top_k)
    except FileNotFoundError as exc:
        raise UserError(
            "semantic index not found — run '2brain graph <repo>' first (or '2brain reindex <repo>')"
        ) from exc
    except ValueError as exc:
        raise UserError(str(exc)) from exc

    if not results:
        print("Query    : no matching context found")
        return

    print(f"Query    : {query_text}")
    for position, item in enumerate(results, start=1):
        _print_query_match(position, item)
