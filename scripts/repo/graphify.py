"""
Runs graphify (the pinned third-party graph extractor) and tidies its output.

graphify ships near-daily and has shipped breaking CLI changes between releases,
so everything that depends on its behaviour — the command lines, the env vars it
reads, the advice text it renders — is confined to this module.
"""

from __future__ import annotations

import json
import os
import subprocess
import threading
import time
from pathlib import Path

from repo.graph_labels import LABELS_FILENAME, StampOutcome, stamp_community_names
from shared import config
from shared.utils import UserError

# Maps our provider names to graphify's backend names.
BACKEND_MAP = {
    "anthropic": "claude",
    "openai": "openai",
    # Routed to the custom "ollama-json" backend (graphify/providers.json)
    # instead of graphify's built-in "ollama" — it sends the OpenAI-style
    # response_format=json_object (Ollama's /v1 endpoint ignores the native
    # "format" key) so local models can't return prose instead of the
    # requested graph JSON (see graphify/providers.json for details).
    "ollama": "ollama-json",
    # Shells out to the `claude` CLI (see Dockerfile.scripts) instead of the
    # metered Anthropic API — uses the Claude subscription token passed as
    # CLAUDE_CODE_OAUTH_TOKEN (docker-compose.yml). graphify's claude-cli backend
    # ignores the generic --model flag entirely; the model must be passed
    # via GRAPHIFY_CLAUDE_CLI_MODEL instead (see _graphify_env).
    "claude-code": "claude-cli",
}

# graphify's `cluster-only` pass (names communities, writes GRAPH_REPORT.md) is
# only worth its cost above this many graph nodes: below it, "communities" are
# partition noise over a graph small enough that a reader could just read all
# the files — this repo measured 35 "communities" over 724 nodes at cohesion
# 0.06-0.09, i.e. no real clusters at all. graph.json's top-level `nodes` list
# is what graphify itself reports as node count.
_GRAPH_CLUSTER_MIN_NODES = int(os.getenv("REPO_GRAPH_CLUSTER_MIN_NODES", "500"))

# Seconds between "still running" lines while graphify works.
_HEARTBEAT_INTERVAL_SECONDS = 20

# Heading graphify's report puts above its freshness advice.
_GRAPH_FRESHNESS_HEADING = "## Graph Freshness"

# Tokens graphify reserves for its own output cap plus system-prompt headroom
# (16384 output + 2000), taken off the Ollama context to size one chunk.
_OLLAMA_CHUNK_RESERVED_TOKENS = 16384 + 2000

# Smallest chunk worth sending to graphify, whatever the context window says.
_OLLAMA_MIN_TOKEN_BUDGET = 4096


def run_with_heartbeat(cmd: list[str], *, cwd: str, label: str, env: dict[str, str] | None = None) -> int:
    """Run cmd (inheriting stdio) while printing a periodic elapsed-time line.

    graphify's own progress output is chunky (per-100-files, per-LLM-chunk) and
    silent in between — a long local-inference run can look hung with nothing
    printed for minutes. This makes "still working" visible without touching
    graphify's stdout.
    """
    start = time.monotonic()
    proc = subprocess.Popen(cmd, cwd=cwd, env=env)
    stop = threading.Event()

    def _tick() -> None:
        while not stop.wait(_HEARTBEAT_INTERVAL_SECONDS):
            elapsed = int(time.monotonic() - start)
            print(f"{label} : still running ({elapsed}s elapsed)...", flush=True)

    ticker = threading.Thread(target=_tick, daemon=True)
    ticker.start()
    try:
        return proc.wait()
    finally:
        stop.set()
        ticker.join()


def graph_node_count(repo_path: str) -> int:
    """Return the node count graphify's own graph.json reports, or 0 if unreadable."""
    graph_path = Path(repo_path) / config.GRAPH_JSON
    if not graph_path.exists():
        return 0
    try:
        data = json.loads(graph_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return 0
    nodes = data.get("nodes") if isinstance(data, dict) else None
    return len(nodes) if isinstance(nodes, list) else 0


def graph_baseline_exists(repo_path: str) -> bool:
    """True when graphify has enough prior output for an incremental `update`."""
    out = Path(repo_path) / config.GRAPHIFY_OUT
    return (out / "graph.json").is_file() and (out / "manifest.json").is_file()


def _graphify_env(provider: str, model: str) -> dict[str, str]:
    """Environment for every graphify subprocess of this run.

    graphify resolves its output directory from GRAPHIFY_OUT once at import
    time (graphify/paths.py) and every reader honours it, so nesting its
    artifacts under our OUT_DIR costs an env var rather than a post-run file
    shuffle. Every graphify invocation must carry it — `update` and
    `cluster-only` included, or they read from and write to graphify's own
    default at the repo root and silently split the output in two.
    """
    env = {**os.environ, "GRAPHIFY_OUT": config.GRAPHIFY_OUT}
    if provider == "claude-code":
        # graphify's claude-cli backend has no --model flag support; it only
        # reads GRAPHIFY_CLAUDE_CLI_MODEL. Without this, the preset's model
        # (e.g. "opus") is silently ignored and the CLI's own default is used.
        env["GRAPHIFY_CLAUDE_CLI_MODEL"] = model
    elif provider == "ollama":
        # The ollama-json provider (graphify/providers.json) reads its model
        # from this env var via model_env_key, so the .env preset's model is
        # also honoured by `graphify update`, which takes no --model flag.
        env["GRAPHIFY_OLLAMA_MODEL"] = model
    return env


def _extract_command(backend: str, provider: str, model: str) -> list[str]:
    """The full `graphify extract` command line for this backend."""
    cmd = ["graphify", "extract", ".", "--backend", backend, "--model", model]
    if provider == "ollama":
        # graphify's default per-chunk budget is 60k tokens, but the
        # ollama-json backend (custom provider) bypasses graphify's num_ctx
        # auto-derive, so the Ollama server default (OLLAMA_NUM_CTX) is the
        # hard ceiling. A chunk bigger than that is silently truncated by
        # Ollama and comes back as broken JSON.
        token_budget = max(_OLLAMA_MIN_TOKEN_BUDGET, config.OLLAMA_NUM_CTX - _OLLAMA_CHUNK_RESERVED_TOKENS)
        cmd.extend(["--max-concurrency", "1", "--token-budget", str(token_budget)])
    return cmd


def _run_cluster_only(repo_path: str, backend: str, provider: str, model: str, env: dict[str, str]) -> None:
    """Name communities and write GRAPH_REPORT.md, unless the graph is too small to cluster.

    As of graphifyy 0.9.x, `extract` deliberately stops after writing
    graph.json + the analysis sidecar — it no longer clusters, names
    communities, or writes GRAPH_REPORT.md itself (that split shipped
    without a matching major-version bump). `graphify update` still does
    this inline, so only the extract path needs this follow-up call.
    GRAPH_REPORT.md is optional: below _GRAPH_CLUSTER_MIN_NODES nodes the
    communities are partition noise, so the call — and its cost — is skipped.
    """
    node_count = graph_node_count(repo_path)
    if node_count < _GRAPH_CLUSTER_MIN_NODES:
        print(
            f"Graphify : skipping cluster-only ({node_count} nodes < "
            f"REPO_GRAPH_CLUSTER_MIN_NODES={_GRAPH_CLUSTER_MIN_NODES}) — "
            "GRAPH_REPORT.md not generated"
        )
        return
    cluster_cmd = ["graphify", "cluster-only", ".", "--backend", backend, "--model", model]
    if provider == "ollama":
        cluster_cmd.extend(["--max-concurrency", "1"])
    print(
        f"Graphify : cluster-only  backend={backend}  model={model}  "
        f"({node_count} nodes; names communities, writes GRAPH_REPORT.md)"
    )
    returncode = run_with_heartbeat(cluster_cmd, cwd=repo_path, label="Cluster", env=env)
    if returncode != 0:
        raise UserError(f"graphify cluster-only exited with code {returncode}")


def _stamp_names(repo_path: str) -> None:
    """Copy graphify's community names into graph.json and say what happened.

    graphify's `update` leaves most nodes unnamed (see repo/graph_labels.py), so
    this runs after every graphify call. A skipped step is reported, never fatal.
    """
    out = Path(repo_path) / config.GRAPHIFY_OUT
    stamp = stamp_community_names(out / "graph.json", out / LABELS_FILENAME)
    if stamp.outcome is StampOutcome.STAMPED:
        print(f"Graphify : named {stamp.renamed} node(s) from {LABELS_FILENAME}")
    elif stamp.outcome in (StampOutcome.NO_LABELS, StampOutcome.INCOMPLETE_LABELS):
        print(f"Graphify : community names not applied ({stamp.outcome.value}) — graph.json left as graphify wrote it")


def run_graphify(repo_path: str, provider: str, model: str, update: bool) -> None:
    """Run graphify (`update` or `extract` + `cluster-only`) and neutralize its advice text."""
    backend = BACKEND_MAP.get(provider)
    if not backend:
        raise UserError(f"provider '{provider}' has no graphify backend — supported: {list(BACKEND_MAP)}")

    env = _graphify_env(provider, model)
    cmd = ["graphify", "update", "."] if update else _extract_command(backend, provider, model)

    print(
        "Scan     : graphify honors .gitignore/.graphifyignore and skips common heavy dirs "
        "(node_modules, dist, build, .next, ...)."
    )
    print(f"Graphify : {'update' if update else 'extract'}  backend={backend}  model={model}")
    returncode = run_with_heartbeat(cmd, cwd=repo_path, label="Graphify", env=env)
    if returncode != 0:
        raise UserError(f"graphify exited with code {returncode}")

    if not update:
        _run_cluster_only(repo_path, backend, provider, model, env)

    _stamp_names(repo_path)
    neutralize_graphify_advice(repo_path)


def rewrite_graph_freshness_advice(text: str, repo_path: str) -> str:
    """Rewrite graphify's own bypass-2brain advice to point at 2brain's commands.

    graphify's report tells a reader to run `graphify update .` /
    `git rev-parse HEAD` / `graphify query` directly — bypassing 2brain, and
    worse, GRAPHIFY_OUT, so a direct `graphify update` would write a second
    graphify-out/ at the repo root outside our managed tree. graphify is
    pinned and ships breaking changes often, so this rewrites the rendered
    text rather than patching graphify itself — a version bump can't break it.
    No '## Graph Freshness' heading → left untouched.
    """
    if _GRAPH_FRESHNESS_HEADING not in text:
        return text
    return (
        text.replace(
            "Run `git rev-parse HEAD` and compare to check if the graph is stale.",
            f"Run `2brain check {repo_path}` to check if the graph is stale.",
        )
        .replace(
            "Run `graphify update .` after code changes (no API cost).",
            f"Run `2brain {repo_path}` after code changes.",
        )
        .replace("run `graphify query`", f'run `2brain query {repo_path} "..."`')
    )


def neutralize_graphify_advice(repo_path: str) -> None:
    """Post-process GRAPH_REPORT.md in place; warn (never fail) if nothing matched."""
    report_path = Path(repo_path) / config.GRAPHIFY_OUT / "GRAPH_REPORT.md"
    if not report_path.exists():
        return
    text = report_path.read_text(encoding="utf-8", errors="replace")
    if _GRAPH_FRESHNESS_HEADING not in text:
        print(f"Graphify : {report_path} has no '{_GRAPH_FRESHNESS_HEADING}' section — advice rewrite skipped")
        return
    rewritten = rewrite_graph_freshness_advice(text, repo_path)
    if rewritten != text:
        report_path.write_text(rewritten, encoding="utf-8")
        print(f"Graphify : rewrote freshness/query advice in {report_path}")
