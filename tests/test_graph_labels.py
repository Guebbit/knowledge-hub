"""Tests for repo.graph_labels: copying graphify's sidecar names onto graph.json nodes.

Fixture shape, mirroring what `graphify update` left behind on a real run:
- code nodes carry a community id but NO name
- one extracted concept node carries a stale, wrong name hint
- the sidecar names every community
"""

from __future__ import annotations

import json
from pathlib import Path

from repo.graph_labels import (
    LABELS_FILENAME,
    Stamp,
    StampOutcome,
    community_ids,
    labels_cover,
    read_labels,
    stamp_community_names,
    with_community_names,
)


def _graph() -> dict:
    """Two code communities (0, 1) unnamed, one concept node (2) with a stale hint."""
    return {
        "directed": False,
        "nodes": [
            {"id": "a", "label": "a()", "community": 0},
            {"id": "b", "label": "b()", "community": 0},
            {"id": "c", "label": "c()", "community": 1},
            {"id": "k", "label": "Concept", "community": 2, "community_name": "Project Config & Docs"},
            {"id": "x", "label": "loose"},
        ],
        "links": [{"source": "a", "target": "b"}],
    }


_LABELS = {"0": "Wiki Generation", "1": "Semantic Index", "2": "Design Notes"}


def _write(tmp_path: Path, graph: dict | None, labels: object | None) -> tuple[Path, Path]:
    """Write graph.json and the sidecar (either may be skipped) and return their paths."""
    graph_path = tmp_path / "graph.json"
    labels_path = tmp_path / LABELS_FILENAME
    if graph is not None:
        graph_path.write_text(json.dumps(graph), encoding="utf-8")
    if labels is not None:
        labels_path.write_text(labels if isinstance(labels, str) else json.dumps(labels), encoding="utf-8")
    return graph_path, labels_path


def test_read_labels_parses_integer_keys(tmp_path: Path) -> None:
    _, labels_path = _write(tmp_path, None, _LABELS)
    assert read_labels(labels_path) == {0: "Wiki Generation", 1: "Semantic Index", 2: "Design Notes"}


def test_read_labels_drops_bad_entries(tmp_path: Path) -> None:
    _, labels_path = _write(tmp_path, None, {"0": "ok", "x": "bad key", "1": 5, "2": ""})
    assert read_labels(labels_path) == {0: "ok"}


def test_read_labels_is_none_when_missing_corrupt_or_not_an_object(tmp_path: Path) -> None:
    assert read_labels(tmp_path / LABELS_FILENAME) is None
    _, corrupt = _write(tmp_path, None, "{not json")
    assert read_labels(corrupt) is None
    _, as_list = _write(tmp_path, None, "[1, 2]")
    assert read_labels(as_list) is None


def test_community_ids_ignores_missing_and_non_integer_ids() -> None:
    nodes = [{"community": 3}, {"community": True}, {"community": "4"}, {"label": "no id"}, "not a node", {"community": 0}]
    assert community_ids(nodes) == {0, 3}


def test_labels_cover_requires_every_id() -> None:
    assert labels_cover({0, 1}, {0: "a", 1: "b", 2: "c"})
    assert not labels_cover({0, 1, 9}, {0: "a", 1: "b"})
    assert labels_cover(set(), {})


def test_with_community_names_names_every_node_and_overrides_stale_hints() -> None:
    graph = _graph()
    named, renamed = with_community_names(graph, {0: "Wiki Generation", 1: "Semantic Index", 2: "Design Notes"})
    by_id = {node["id"]: node for node in named["nodes"]}
    assert by_id["a"]["community_name"] == "Wiki Generation"
    assert by_id["c"]["community_name"] == "Semantic Index"
    assert by_id["k"]["community_name"] == "Design Notes"
    assert "community_name" not in by_id["x"]
    assert renamed == 4
    assert named["links"] == graph["links"]


def test_with_community_names_does_not_modify_its_input() -> None:
    graph = _graph()
    with_community_names(graph, {0: "Wiki Generation", 1: "Semantic Index", 2: "Design Notes"})
    assert "community_name" not in graph["nodes"][0]
    assert graph["nodes"][3]["community_name"] == "Project Config & Docs"


def test_stamp_writes_names_into_graph_json(tmp_path: Path) -> None:
    graph_path, labels_path = _write(tmp_path, _graph(), _LABELS)
    assert stamp_community_names(graph_path, labels_path) == Stamp(StampOutcome.STAMPED, 4)
    names = {node["id"]: node.get("community_name") for node in json.loads(graph_path.read_text())["nodes"]}
    assert names == {"a": "Wiki Generation", "b": "Wiki Generation", "c": "Semantic Index", "k": "Design Notes", "x": None}
    assert not (tmp_path / "graph.json.tmp").exists()


def test_stamp_twice_changes_nothing(tmp_path: Path) -> None:
    graph_path, labels_path = _write(tmp_path, _graph(), _LABELS)
    stamp_community_names(graph_path, labels_path)
    before = graph_path.read_text()
    assert stamp_community_names(graph_path, labels_path) == Stamp(StampOutcome.ALREADY_CURRENT)
    assert graph_path.read_text() == before


def test_stamp_leaves_the_graph_alone_when_the_sidecar_misses_a_community(tmp_path: Path) -> None:
    graph_path, labels_path = _write(tmp_path, _graph(), {"0": "Wiki Generation", "1": "Semantic Index"})
    before = graph_path.read_text()
    assert stamp_community_names(graph_path, labels_path) == Stamp(StampOutcome.INCOMPLETE_LABELS)
    assert graph_path.read_text() == before


def test_stamp_reports_a_missing_sidecar_and_a_missing_graph(tmp_path: Path) -> None:
    graph_path, labels_path = _write(tmp_path, _graph(), None)
    assert stamp_community_names(graph_path, labels_path) == Stamp(StampOutcome.NO_LABELS)
    other = tmp_path / "empty"
    other.mkdir()
    assert stamp_community_names(other / "graph.json", other / LABELS_FILENAME) == Stamp(StampOutcome.NO_GRAPH)
