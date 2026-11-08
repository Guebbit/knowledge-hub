"""Characterization tests for index.semantic_query: validate, score, expand, shape."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from repo import index
from shared import config


def _build(repo: Path, docs: dict[str, str]) -> None:
    """Write docs under .2brain/ (the indexed artifact allowlist) and build the index."""
    out = repo / config.OUT_DIR
    out.mkdir(parents=True, exist_ok=True)
    (out / "EXECUTION.md").write_text("# Execution\n\nRun the unit tests with pytest quickly.\n")
    for name, text in docs.items():
        (out / name).write_text(text)
    index.build_index(str(repo), runtime_metadata={"provider": "x", "model": "y", "mode": "t", "head": ""})


@pytest.fixture
def indexed(tmp_path):
    _build(tmp_path, {
        "REPO_MEMORY.md": "# Memory\n\nDeploy with docker compose up on the staging server every Friday afternoon.\n",
    })
    return str(tmp_path)


class TestValidate:
    @pytest.mark.parametrize("text", ["", "   ", "\n\t"])
    def test_blank_query_is_rejected(self, indexed, text):
        with pytest.raises(ValueError, match="empty"):
            index.semantic_query(indexed, text=text)

    def test_missing_index_raises_file_not_found(self, tmp_path):
        with pytest.raises(FileNotFoundError):
            index.semantic_query(str(tmp_path), text="anything")

    def test_index_without_chunks_is_rejected(self, tmp_path):
        path = tmp_path / config.OUT_DIR / "repo-index.json"
        path.parent.mkdir(parents=True)
        path.write_text(json.dumps({"idf": {}, "chunks": "nope"}))
        with pytest.raises(ValueError, match="idf/chunks"):
            index.semantic_query(str(tmp_path), text="anything")


class TestScoreAndShape:
    def test_matching_chunk_is_returned_with_the_documented_fields(self, indexed):
        [first, *_] = index.semantic_query(indexed, text="how do I run the unit tests")

        assert set(first) == {"score", "base_score", "kind", "source", "text"}
        assert "pytest" in first["text"]
        assert first["score"] > 0

    def test_query_of_unknown_terms_returns_nothing(self, indexed):
        assert index.semantic_query(indexed, text="zzzzqqqq xxxxyyyy") == []

    def test_results_are_sorted_best_first(self, indexed):
        results = index.semantic_query(indexed, text="tests pytest deploy staging")
        scores = [r["score"] for r in results]
        assert scores == sorted(scores, reverse=True)

    def test_top_k_limits_results_and_floors_at_one(self, indexed):
        assert len(index.semantic_query(indexed, text="tests deploy", top_k=1)) == 1
        assert len(index.semantic_query(indexed, text="tests deploy", top_k=0)) == 1

    def test_each_source_appears_at_most_the_per_source_cap(self, indexed):
        results = index.semantic_query(indexed, text="tests pytest deploy staging", top_k=20)
        per_source: dict[str, int] = {}
        for r in results:
            per_source[r["source"]] = per_source.get(r["source"], 0) + 1
        assert max(per_source.values()) <= index._MAX_CHUNKS_PER_SOURCE


class TestExpansion:
    def test_a_close_race_does_not_expand_the_query(self):
        scored = [{"base_score": 0.50}, {"base_score": 0.49}]
        assert index._confident_seed(scored) is False

    def test_a_clear_winner_may_seed_expansion(self):
        scored = [{"base_score": 0.9}, {"base_score": 0.1}]
        assert index._confident_seed(scored) is True

    def test_a_single_candidate_is_confident(self):
        assert index._confident_seed([{"base_score": 0.1}]) is True
