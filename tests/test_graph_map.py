"""Tests for repo.graph_map (pure converter) and repo.floorplan (pinned fetch, confined run)."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from repo import floorplan, graph_map
from repo.graph_data import parse_graph
from shared.utils import UserError

_GROUPED = {
    "": ["README.md", "setup.py"],
    "src": ["src/a.ts", "src/b.ts"],
    "src/internal": ["src/internal/c.ts"],
    "tests": ["tests/a.test.ts"],
    "docs": ["docs/guide.md"],
}
_CODE = {"setup.py", "src/a.ts", "src/b.ts", "src/internal/c.ts", "tests/a.test.ts"}


def _arch(summaries=None, graph=None, grouped=None, code=None):
    return graph_map.to_architecture(
        "demo",
        _GROUPED if grouped is None else grouped,
        summaries or {},
        graph,
        _CODE if code is None else code,
    )


def _nodes_by_id(arch):
    return {n["id"]: n for n in arch["nodes"]}


class TestFirstSentence:
    def test_cuts_at_the_first_full_stop(self):
        assert graph_map.first_sentence("Does X. Then does Y.") == "Does X."

    def test_strips_inline_markdown(self):
        assert graph_map.first_sentence("`src/` is the **core** tree.") == "src/ is the core tree."

    def test_does_not_cut_inside_a_dotted_name(self):
        assert graph_map.first_sentence("Reads config.json for settings. Done.") == "Reads config.json for settings."

    def test_long_text_is_truncated_with_an_ellipsis(self):
        out = graph_map.first_sentence("word " * 100)
        assert len(out) <= 200 and out.endswith("…")

    def test_empty(self):
        assert graph_map.first_sentence("") == ""


class TestToArchitecture:
    def test_modules_without_code_are_left_out(self):
        assert "docs" not in _nodes_by_id(_arch())

    def test_root_node_catches_everything_unclaimed(self):
        root = _nodes_by_id(_arch())["root"]
        assert root["paths"] == ["**"] and root["label"] == "Repository root"

    def test_module_is_claimed_by_its_directory(self):
        assert _nodes_by_id(_arch())["src"]["paths"] == ["src"]

    def test_nested_module_points_at_its_parent(self):
        nodes = _nodes_by_id(_arch())
        assert nodes["src.internal"]["parent"] == "src" and "parent" not in nodes["src"]

    def test_parent_skips_a_left_out_module(self):
        grouped = {"a": ["a/x.md"], "a/b": ["a/b/x.ts"], "a/b/c": ["a/b/c/y.ts"]}
        nodes = _nodes_by_id(_arch(grouped=grouped, code={"a/b/x.ts", "a/b/c/y.ts"}))
        assert nodes["a.b.c"]["parent"] == "a.b" and "a" not in nodes

    def test_test_trees_get_the_test_kind(self):
        nodes = _nodes_by_id(_arch())
        assert nodes["tests"]["kind"] == "test" and nodes["src"]["kind"] == "library"

    def test_summary_is_the_first_sentence_and_only_when_known(self):
        nodes = _nodes_by_id(_arch(summaries={"src": "Core code. More text."}))
        assert nodes["src"]["summary"] == "Core code."
        assert "summary" not in nodes["tests"]

    def test_ids_are_schema_legal_and_unique(self):
        grouped = {"a b": ["a b/x.ts"], "a_b": ["a_b/x.ts"], "unassigned": ["unassigned/x.ts"]}
        code = {"a b/x.ts", "a_b/x.ts", "unassigned/x.ts"}
        ids = [n["id"] for n in _arch(grouped=grouped, code=code)["nodes"]]
        assert len(set(ids)) == 3 and "unassigned" not in ids
        assert all(all(c.isalnum() or c in "_.-" for c in i) for i in ids)

    def test_empty_graph_gives_no_nodes(self):
        assert _arch(grouped={}, code=set())["nodes"] == []


class TestExtraEdges:
    @staticmethod
    def _graph(relation="calls", target="src/internal/c.ts"):
        return parse_graph({
            "nodes": [
                {"id": "a", "label": "a", "source_file": "src/a.ts"},
                {"id": "c", "label": "c", "source_file": target},
            ],
            "links": [{"source": "a", "target": "c", "relation": relation}],
        })

    def test_call_edge_between_mapped_files(self):
        assert _arch(graph=self._graph())["edges"] == [
            {"from": "src/a.ts", "to": "src/internal/c.ts", "kind": "call", "label": "calls"}
        ]

    @pytest.mark.parametrize("relation", ["imports", "contains", "references", "semantically_similar_to"])
    def test_other_relations_are_not_drawn(self, relation):
        assert _arch(graph=self._graph(relation))["edges"] == []

    def test_edge_to_a_file_floorplan_did_not_scan_is_dropped(self):
        assert _arch(graph=self._graph(target="docs/guide.md"))["edges"] == []

    def test_no_graph_no_edges(self):
        assert _arch(graph=None)["edges"] == []


class TestToDescriptions:
    def test_one_sentence_per_mapped_file(self):
        out = graph_map.to_descriptions({"src/a.ts": "Does A. More."}, _CODE)
        assert out == {"files": {"src/a.ts": {"description": "Does A."}}}

    def test_blank_purpose_and_unmapped_files_get_no_entry(self):
        out = graph_map.to_descriptions({"src/a.ts": "", "docs/guide.md": "A guide."}, _CODE)
        assert out == {"files": {}}


class TestChildEnvironment:
    def test_secrets_are_dropped(self):
        env = floorplan._child_env({"PATH": "/bin", "ANTHROPIC_API_KEY": "x", "CODEX_THREAD_ID": "1", "HOME": "/h"})
        assert env == {"PATH": "/bin", "HOME": "/h"}


class TestNodeCommand:
    def test_is_confined_to_read_repo_and_checkout_and_write_the_output_dir(self):
        command = floorplan._node_command(Path("/c/s.mjs"), Path("/r"), Path("/c"), Path("/r/.2brain/map"), ["x"])
        assert command[:2] == ["node", "--permission"]
        assert "--allow-fs-write=/r/.2brain/map" in command
        assert [c for c in command if c.startswith("--allow-fs-write")] == ["--allow-fs-write=/r/.2brain/map"]
        assert command[-2:] == ["/c/s.mjs", "x"]


class TestPin:
    def test_pin_is_a_full_sha(self):
        assert len(floorplan.FLOORPLAN_SHA) == 40 and set(floorplan.FLOORPLAN_SHA) <= set("0123456789abcdef")

    def test_fetch_refuses_a_checkout_at_another_commit(self, tmp_path, monkeypatch):
        """If git ends up somewhere other than the pin, nothing may run."""
        def fake_capture(_path, args):
            out = "f" * 40 if args[:1] == ["rev-parse"] else ""
            return subprocess.CompletedProcess(args, 0, stdout=out, stderr="")

        monkeypatch.setattr(floorplan.git, "capture", fake_capture)
        checkout = tmp_path / "fp"
        with pytest.raises(UserError, match="refusing to run"):
            floorplan._fetch_pinned(checkout)
        assert not checkout.exists()

    def test_fetch_failure_is_a_user_error(self, tmp_path, monkeypatch):
        monkeypatch.setattr(
            floorplan.git, "capture", lambda _p, args: subprocess.CompletedProcess(args, 1, stdout="", stderr="no network")
        )
        with pytest.raises(UserError, match="no network"):
            floorplan._fetch_pinned(tmp_path / "fp")

    def test_dirty_or_wrong_checkout_is_not_reused(self, tmp_path, monkeypatch):
        (tmp_path / ".git").mkdir()
        answers = {"rev-parse": floorplan.FLOORPLAN_SHA, "status": " M file"}
        monkeypatch.setattr(floorplan.git, "output", lambda _p, args: answers[args[0]])
        assert floorplan._checkout_is_pinned(tmp_path) is False

    def test_clean_pinned_checkout_is_reused(self, tmp_path, monkeypatch):
        (tmp_path / ".git").mkdir()
        answers = {"rev-parse": floorplan.FLOORPLAN_SHA, "status": ""}
        monkeypatch.setattr(floorplan.git, "output", lambda _p, args: answers[args[0]])
        assert floorplan._checkout_is_pinned(tmp_path) is True
