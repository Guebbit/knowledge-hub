"""Tests for repo.graph_data parsing and repo.graph_query lookups on a hand-built graph.

Shape of the fixture (files a, b, c linked a-b-c, d alone, two files named util):

    a.ts --imports--> b.ts --calls--> c.ts          d.ts (isolated)
    a.ts contains run(), b.ts contains helper(), c.ts contains helper()
"""

from __future__ import annotations

import json

import pytest

from repo import graph_query
from repo.graph_data import Graph, load_model, parse_graph
from repo.layers import run_structure
from shared import config
from shared.utils import UserError


def _node(ident: str, label: str, path: str, community: int, kind: str = "") -> dict:
    return {
        "id": ident,
        "label": label,
        "source_file": path,
        "community": community,
        "community_name": f"group-{community}",
        "metadata": {"kind": kind},
    }


_RAW = {
    "nodes": [
        _node("a", "a.ts", "a.ts", 0, "file"),
        _node("b", "b.ts", "b.ts", 0, "file"),
        _node("c", "c.ts", "c.ts", 1, "file"),
        _node("d", "d.ts", "d.ts", 2, "file"),
        _node("a_run", "run()", "a.ts", 0, "function"),
        _node("b_helper", "helper()", "b.ts", 0, "function"),
        _node("c_helper", "helper()", "c.ts", 1, "function"),
    ],
    "links": [
        {"source": "a", "target": "b", "relation": "imports_from"},
        {"source": "b_helper", "target": "c_helper", "relation": "calls"},
        {"source": "a", "target": "a_run", "relation": "contains"},
        {"source": "b", "target": "b_helper", "relation": "contains"},
        {"source": "c", "target": "c_helper", "relation": "contains"},
        {"source": "a", "target": "ghost", "relation": "imports_from"},
    ],
}


@pytest.fixture
def graph() -> Graph:
    return parse_graph(_RAW)


class TestParseGraph:
    def test_keeps_labels_communities_and_relations(self, graph):
        assert graph.nodes["a_run"].label == "run()"
        assert graph.nodes["c"].community_name == "group-1"
        assert {e.relation for e in graph.edges} == {"imports_from", "calls", "contains"}

    def test_edge_to_an_unknown_node_is_dropped(self, graph):
        assert all(e.target != "ghost" for e in graph.edges)

    def test_missing_file_is_none(self, tmp_path):
        assert load_model(tmp_path / "nope.json") is None

    def test_edges_container_variants(self):
        raw = {**_RAW, "edges": _RAW["links"]}
        del raw["links"]
        assert len(parse_graph(raw).edges) == 5


class TestResolve:
    def test_by_id(self, graph):
        assert [n.id for n in graph_query.resolve(graph, "a_run").nodes] == ["a_run"]

    def test_by_file_path_gives_every_node_in_the_file(self, graph):
        assert {n.id for n in graph_query.resolve(graph, "a.ts").nodes} == {"a", "a_run"}

    def test_leading_dot_slash_is_ignored(self, graph):
        assert graph_query.resolve(graph, "./b.ts").nodes

    def test_unique_label(self, graph):
        assert [n.id for n in graph_query.resolve(graph, "RUN()").nodes] == ["a_run"]

    def test_shared_label_is_ambiguous(self, graph):
        resolution = graph_query.resolve(graph, "helper()")
        assert resolution.nodes == () and len(resolution.candidates) == 2

    def test_unknown(self, graph):
        assert graph_query.resolve(graph, "zzz") == graph_query.Resolution()


class TestOverview:
    def test_counts(self, graph):
        result = graph_query.overview(graph)
        assert (result["nodes"], result["edges"], result["files"]) == (7, 5, 4)

    def test_communities_largest_first(self, graph):
        assert [c["id"] for c in graph_query.overview(graph)["communities"]][0] == 0

    def test_hub_files_count_distinct_other_files(self, graph):
        hubs = {h["path"]: h["connected_files"] for h in graph_query.overview(graph)["hub_files"]}
        assert hubs == {"a.ts": 1, "b.ts": 2, "c.ts": 1}

    def test_empty_graph(self):
        assert graph_query.overview(Graph({}, ())) == {
            "nodes": 0, "edges": 0, "files": 0, "communities": [], "hub_files": [],
        }


class TestFind:
    def test_matches_label_path_or_community_name(self, graph):
        assert graph_query.find(graph, ["group-2"])["matches"][0]["id"] == "d"

    def test_more_matching_words_rank_higher(self, graph):
        ids = [m["id"] for m in graph_query.find(graph, ["helper", "c.ts"])["matches"]]
        assert ids.index("c_helper") < ids.index("b_helper")

    def test_kind_filter(self, graph):
        kinds = {m["kind"] for m in graph_query.find(graph, ["ts"], kind="function")["matches"]}
        assert kinds <= {"function"}

    def test_limit(self, graph):
        assert len(graph_query.find(graph, ["ts"], limit=2)["matches"]) == 2

    def test_no_words_matches_nothing(self, graph):
        assert graph_query.find(graph, [])["matches"] == []


class TestShow:
    def test_file_shows_only_edges_leaving_the_file(self, graph):
        result = graph_query.show(graph, "a.ts")
        assert result["node"]["id"] == "a"
        assert [n["id"] for n in result["out"]["imports_from"]] == ["b"]
        assert "contains" not in result["out"]

    def test_outgoing_and_incoming_edges_of_a_symbol(self, graph):
        result = graph_query.show(graph, "b_helper")
        assert [n["id"] for n in result["out"]["calls"]] == ["c_helper"]
        assert [n["id"] for n in result["in"]["contains"]] == ["b"]

    def test_symbol_incoming_edge_is_grouped_by_relation(self, graph):
        assert [n["id"] for n in graph_query.show(graph, "c_helper")["in"]["calls"]] == ["b_helper"]

    def test_community_has_a_size(self, graph):
        assert graph_query.show(graph, "c.ts")["community"] == {"id": 1, "name": "group-1", "size": 2}

    def test_ambiguous_reference_lists_candidates(self, graph):
        result = graph_query.show(graph, "helper()")
        assert result["error"] == "ambiguous" and len(result["candidates"]) == 2

    def test_unknown_reference(self, graph):
        assert graph_query.show(graph, "zzz") == {"error": "not found", "ref": "zzz"}


class TestPath:
    def test_file_to_file_through_a_symbol_edge(self, graph):
        result = graph_query.path(graph, "a.ts", "c.ts")
        assert result["found"] is True
        assert result["files"] == ["a.ts", "b.ts", "c.ts"]
        assert [s["via"] for s in result["chain"]][1:] == ["imports_from", "contains", "calls"]

    def test_direction_is_reported(self, graph):
        chain = graph_query.path(graph, "c.ts", "a.ts")["chain"]
        assert chain[1]["direction"] == "in"

    def test_no_route(self, graph):
        assert graph_query.path(graph, "a.ts", "d.ts") == {"found": False, "from": "a.ts", "to": "d.ts"}

    def test_same_file_is_a_zero_hop_path(self, graph):
        assert graph_query.path(graph, "a.ts", "a_run")["hops"] == 0

    def test_ambiguous_endpoint(self, graph):
        assert graph_query.path(graph, "helper()", "a.ts")["error"] == "ambiguous"

    def test_unknown_endpoint(self, graph):
        assert graph_query.path(graph, "a.ts", "zzz")["error"] == "not found"

    def test_empty_graph(self):
        assert graph_query.path(Graph({}, ()), "a", "b")["error"] == "not found"


class TestRunStructure:
    @pytest.fixture
    def repo_with_graph(self, tmp_path):
        target = tmp_path / config.GRAPH_JSON
        target.parent.mkdir(parents=True)
        target.write_text(json.dumps(_RAW))
        return str(tmp_path)

    def test_prints_json_and_succeeds(self, repo_with_graph, capsys):
        code = run_structure(repo_with_graph, "path", ["a.ts", "c.ts"], kind=None, limit=15, pretty=False)
        assert code == 0 and json.loads(capsys.readouterr().out)["found"] is True

    def test_error_answers_exit_nonzero(self, repo_with_graph, capsys):
        assert run_structure(repo_with_graph, "show", ["zzz"], kind=None, limit=15, pretty=False) == 1
        assert json.loads(capsys.readouterr().out)["error"] == "not found"

    def test_missing_graph_is_a_user_error(self, tmp_path):
        with pytest.raises(UserError):
            run_structure(str(tmp_path), "overview", [], kind=None, limit=15, pretty=False)

    @pytest.mark.parametrize(("action", "args"), [("path", ["a.ts"]), ("show", []), ("find", []), ("overview", ["x"])])
    def test_wrong_argument_count(self, repo_with_graph, action, args):
        with pytest.raises(UserError):
            run_structure(repo_with_graph, action, args, kind=None, limit=15, pretty=False)


class TestFindRanksExactNamesFirst:
    """`find asyncAction` must put the file asyncAction.ts above the interface IAsyncAction."""

    @pytest.fixture
    def named(self) -> Graph:
        return parse_graph({
            "nodes": [
                _node("iface", "IAsyncAction", "src/types.ts", 0, "interface"),
                _node("file", "asyncAction.ts", "src/asyncAction.ts", 0, "file"),
                _node("fn", "runAsyncAction()", "src/run.ts", 0, "function"),
            ],
            "links": [],
        })

    def test_file_with_the_exact_name_ranks_first(self, named):
        assert graph_query.find(named, ["asyncAction"])["matches"][0]["id"] == "file"

    def test_exact_label_match_beats_a_longer_name(self, named):
        assert graph_query.find(named, ["IAsyncAction"])["matches"][0]["id"] == "iface"

    def test_partial_matches_are_still_returned(self, named):
        assert {m["id"] for m in graph_query.find(named, ["asyncAction"])["matches"]} == {"iface", "file", "fn"}
