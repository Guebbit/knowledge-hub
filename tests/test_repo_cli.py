"""Graph gating, state-file readers, layer building and git-status parsing (repo/graphify, state, layers)."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from repo import git, graphify, layers
from repo import state as repo_state
from shared.providers import LlmTarget


def _git_commit(path: Path) -> str:
    """Init a git repo at `path` with one commit, returning its HEAD sha."""
    subprocess.run(["git", "init", "-q"], cwd=path, check=True)
    subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=path, check=True)
    subprocess.run(["git", "config", "user.name", "Test"], cwd=path, check=True)
    (path / "README.md").write_text("hello")
    subprocess.run(["git", "add", "-A"], cwd=path, check=True)
    subprocess.run(["git", "commit", "-q", "-m", "first"], cwd=path, check=True)
    return subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=path, capture_output=True, text=True, check=True
    ).stdout.strip()

def _write_graph(path: Path, node_count: int) -> None:
    graphify_out = path / ".2brain" / "graphify-out"
    graphify_out.mkdir(parents=True, exist_ok=True)
    (graphify_out / "graph.json").write_text(json.dumps({"nodes": [{}] * node_count, "links": []}))


class TestGraphNodeCount:
    def test_reads_node_count_from_graph_json(self, tmp_path):
        _write_graph(tmp_path, 724)
        assert graphify.graph_node_count(str(tmp_path)) == 724

    def test_missing_graph_json_is_zero(self, tmp_path):
        assert graphify.graph_node_count(str(tmp_path)) == 0

    def test_invalid_json_is_zero(self, tmp_path):
        graphify_out = tmp_path / ".2brain" / "graphify-out"
        graphify_out.mkdir(parents=True)
        (graphify_out / "graph.json").write_text("not json")
        assert graphify.graph_node_count(str(tmp_path)) == 0


class TestGraphReportIsOptional:
    def test_graph_report_is_not_a_required_pipeline_artifact(self):
        assert all("GRAPH_REPORT" not in str(p) for p in layers._REQUIRED_PIPELINE_ARTIFACTS)

    def test_execution_md_is_still_required(self):
        assert any(str(p).endswith("EXECUTION.md") for p in layers._REQUIRED_PIPELINE_ARTIFACTS)


class TestStateLayerRefresh:
    """The graph baseline may only advance when graphify runs, or --check reports
    a stale graph as fresh. But the wiki and arch layers rebuild the *index*, and
    leaving the graph layer's record in place made .2brain-state.json describe an
    index that no longer existed (72 chunks recorded against 585 on disk).
    """

    @pytest.fixture
    def state_repo(self, tmp_path, monkeypatch):
        monkeypatch.setattr(git, "in_repo", lambda _: True)
        state = tmp_path / ".2brain" / ".2brain-state.json"
        state.parent.mkdir(parents=True, exist_ok=True)
        state.write_text(json.dumps({
            "generated_at": "2026-09-13T14:11:42+00:00",
            "head": "0bafcf31",
            "threshold": 5,
            "layers": {"index": {"chunk_count": 72}},
        }))
        return state

    def test_head_stays_pinned_while_layers_refresh(self, tmp_path, state_repo):
        repo_state.refresh_state_layers(str(tmp_path), pipeline={"index": {"chunk_count": 585}}, head="0bafcf31")

        written = json.loads(state_repo.read_text())
        assert written["head"] == "0bafcf31", "the graph baseline must not move"
        assert written["layers"]["index"]["chunk_count"] == 585

    def test_records_this_run_did_not_rebuild_carry_over(self, tmp_path, state_repo):
        """A reindex or wiki run after arch must keep arch's timing — it feeds the next estimate."""
        state = json.loads(state_repo.read_text())
        state["layers"]["arch"] = {"seconds_per_file": 38.0}
        state_repo.write_text(json.dumps(state))

        repo_state.refresh_state_layers(str(tmp_path), pipeline={"index": {"chunk_count": 585}}, head="0bafcf31")

        layers = json.loads(state_repo.read_text())["layers"]
        assert layers["arch"] == {"seconds_per_file": 38.0}
        assert layers["index"]["chunk_count"] == 585

    def test_empty_head_writes_nothing(self, tmp_path, monkeypatch):
        monkeypatch.setattr(git, "in_repo", lambda _: True)

        repo_state.refresh_state_layers(str(tmp_path), pipeline={"index": {}}, head="")

        assert not (tmp_path / ".2brain" / ".2brain-state.json").exists(), (
            "writing a baseline here would silently move it to HEAD"
        )


class TestBaselineHead:
    """_baseline_head reads the pinned graph commit without read_state()'s chatter.

    Callers (_wiki, _arch, _all) read it once and pass the same value to both
    build_layers (stamping) and refresh_state_layers (pinning) — see C1.
    """

    def test_missing_state_is_empty(self, tmp_path):
        assert repo_state.baseline_head(str(tmp_path)) == ""

    def test_corrupt_state_is_empty(self, tmp_path):
        state = tmp_path / ".2brain" / ".2brain-state.json"
        state.parent.mkdir(parents=True, exist_ok=True)
        state.write_text("{not json")

        assert repo_state.baseline_head(str(tmp_path)) == ""

    def test_reads_the_recorded_head(self, tmp_path):
        state = tmp_path / ".2brain" / ".2brain-state.json"
        state.parent.mkdir(parents=True, exist_ok=True)
        state.write_text(json.dumps({"head": "ad8d8602"}))

        assert repo_state.baseline_head(str(tmp_path)) == "ad8d8602"


class TestArchRate:
    """A1: the estimate for the next arch run reads the last recorded rate from
    state, never inventing one from a missing or malformed record.
    """

    def test_missing_state_is_none(self, tmp_path):
        assert repo_state.arch_rate(str(tmp_path)) is None

    def test_no_arch_layer_recorded_yet_is_none(self, tmp_path):
        state = tmp_path / ".2brain" / ".2brain-state.json"
        state.parent.mkdir(parents=True, exist_ok=True)
        state.write_text(json.dumps({"head": "abc", "layers": {"index": {}}}))

        assert repo_state.arch_rate(str(tmp_path)) is None

    def test_reads_the_recorded_rate(self, tmp_path):
        state = tmp_path / ".2brain" / ".2brain-state.json"
        state.parent.mkdir(parents=True, exist_ok=True)
        state.write_text(json.dumps({"head": "abc", "layers": {"arch": {"seconds_per_file": 4.5}}}))

        assert repo_state.arch_rate(str(tmp_path)) == 4.5

    def test_corrupt_state_is_none(self, tmp_path):
        state = tmp_path / ".2brain" / ".2brain-state.json"
        state.parent.mkdir(parents=True, exist_ok=True)
        state.write_text("{not json")

        assert repo_state.arch_rate(str(tmp_path)) is None


class TestBuildLayersHeadIsExplicit:
    """C1: build_layers no longer resolves HEAD itself — every artifact it
    writes must stamp exactly the head the caller passes, even when the real
    git HEAD has since moved on (e.g. an unrelated commit mid-run).
    """

    def test_stamps_the_explicit_head_not_live_git_head(self, tmp_path):
        live_head = _git_commit(tmp_path)
        fake_head = "deadbeef"
        assert fake_head != live_head

        out = tmp_path / ".2brain"
        out.mkdir()
        (out / "EXECUTION.md").write_text("# Execution Knowledge\n")

        layers.build_layers(
            str(tmp_path), LlmTarget("ollama", "qwen3:8b"), mode="extract", ai_target="neutral", head=fake_head
        )

        context = (out / "REPO_CONTEXT.md").read_text()
        assert f"commit `{fake_head}`" in context
        assert live_head not in context


_FRESHNESS_FIXTURE = """\
## Graph Freshness

- Built from commit: `ad8d8602`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Knowledge Gaps

- **12 isolated node(s)** — run `graphify query` to explore isolated nodes.
"""


class TestGraphFreshnessAdviceRewrite:
    """C4: graphify's own report tells the reader to bypass 2brain (and,
    without GRAPHIFY_OUT, to write a second graphify-out/ at the repo root).
    graphify is pinned and ships breaking changes often, so this is a text
    rewrite on our side rather than a patch to graphify itself.
    """

    def test_rewrites_freshness_and_query_advice(self):
        rewritten = graphify.rewrite_graph_freshness_advice(_FRESHNESS_FIXTURE, "/repo")

        assert "git rev-parse HEAD" not in rewritten
        assert "graphify update ." not in rewritten
        assert "graphify query" not in rewritten
        assert "2brain check /repo" in rewritten
        assert "2brain /repo" in rewritten
        assert "2brain query /repo" in rewritten

    def test_report_without_the_heading_is_unchanged(self):
        text = "# Graph Report\n\n## Summary\n\n- 5 nodes\n"
        assert graphify.rewrite_graph_freshness_advice(text, "/repo") == text


class TestReindexRegeneratesExecution:
    """EXECUTION.md is deterministic and free, so `2brain reindex` should not
    need a full `2brain graph` run to pick up an EXECUTION.md fix.
    """

    def test_reindex_rewrites_execution_md_from_current_repo_metadata(self, tmp_path):
        _git_commit(tmp_path)
        (tmp_path / "package.json").write_text(json.dumps({"scripts": {"test": "jest"}}))

        out = tmp_path / ".2brain"
        out.mkdir()
        (out / "EXECUTION.md").write_text("stale placeholder\n")

        layers.run_reindex(str(tmp_path), LlmTarget("ollama", "qwen3:8b"), ai_target="neutral")

        content = (out / "EXECUTION.md").read_text()
        assert "npm run test" in content
        assert "stale placeholder" not in content



@pytest.mark.parametrize(
    ("stdout", "expected"),
    [
        ("R  new.txt\0old.txt\0", {"new.txt"}),
        ("C  copy.txt\0src.txt\0", {"copy.txt"}),
        ("?? fresh.txt\0", {"fresh.txt"}),
        (" M edited.txt\0", {"edited.txt"}),
        ("A  with space.txt\0", {"with space.txt"}),
        ("R  a.txt\0b.txt\0 M c.txt\0", {"a.txt", "c.txt"}),
        ("", set()),
    ],
)
def test_parse_porcelain_z(stdout, expected):
    """Rename/copy keep the new path; the trailing old-path field is skipped."""
    assert repo_state.parse_porcelain_z(stdout) == expected
