"""REPO_NONINTERACTIVE makes every prompt behave exactly like "no terminal"."""

from __future__ import annotations

import sys

import pytest

from repo import layers, options, scope
from shared import cli


@pytest.fixture
def real_terminal(monkeypatch):
    """A stdin that claims to be a terminal, and an input() that must never be reached unless a test allows it."""
    monkeypatch.setattr(sys.stdin, "isatty", lambda: True)
    monkeypatch.delenv(cli.NONINTERACTIVE_ENV, raising=False)


class TestDecideCanPrompt:
    @pytest.mark.parametrize(
        ("env", "tty", "expected"),
        [
            ({}, True, True),
            ({}, False, False),
            ({cli.NONINTERACTIVE_ENV: "1"}, True, False),
            ({cli.NONINTERACTIVE_ENV: "TRUE"}, True, False),
            ({cli.NONINTERACTIVE_ENV: " yes "}, True, False),
            ({cli.NONINTERACTIVE_ENV: "0"}, True, True),
            ({cli.NONINTERACTIVE_ENV: ""}, True, True),
            ({cli.NONINTERACTIVE_ENV: "1"}, False, False),
        ],
    )
    def test_table(self, env, tty, expected):
        assert cli.decide_can_prompt(env, tty) is expected


class TestEveryPromptSiteHonoursTheSwitch:
    @pytest.fixture(autouse=True)
    def _no_input(self, monkeypatch):
        monkeypatch.setattr("builtins.input", lambda *_: pytest.fail("prompted although REPO_NONINTERACTIVE=1"))

    def test_ai_target_defaults_to_neutral(self, real_terminal, monkeypatch):
        monkeypatch.setenv(cli.NONINTERACTIVE_ENV, "1")
        monkeypatch.delenv("REPO_AI_TARGET", raising=False)
        assert options.resolve_ai_target(None) == "neutral"

    def test_scope_documents_everything_and_writes_no_file(self, real_terminal, monkeypatch, tmp_path):
        monkeypatch.setenv(cli.NONINTERACTIVE_ENV, "1")
        monkeypatch.delenv("REPO_INCLUDE", raising=False)
        monkeypatch.delenv("REPO_EXCLUDE", raising=False)
        resolved = scope.resolve(str(tmp_path))
        assert resolved.is_empty
        assert not scope.scope_file(str(tmp_path)).exists()


class TestEofOnTheAiTargetPrompt:
    def test_unreadable_stdin_falls_back_to_neutral_instead_of_crashing(self, real_terminal, monkeypatch):
        def eof(*_):
            raise EOFError

        monkeypatch.setattr("builtins.input", eof)
        monkeypatch.delenv("REPO_AI_TARGET", raising=False)
        assert options.resolve_ai_target(None) == "neutral"


class TestBaselineStaysPinnedWithoutGraphify:
    """reindex and remember never run graphify, so they must not move the graph baseline."""

    @pytest.fixture
    def recorded(self, monkeypatch):
        calls: list[tuple[str, str]] = []
        monkeypatch.setattr(layers, "require_pipeline_artifacts", lambda _r: None)
        monkeypatch.setattr(layers, "execution_generate", lambda _r: None)
        monkeypatch.setattr(layers, "baseline_head", lambda _r: "pinned123")
        monkeypatch.setattr(layers.git, "resolve_head", lambda _r: "moved456")
        monkeypatch.setattr(layers, "build_layers", lambda *_a, **_k: {})
        monkeypatch.setattr(
            "repo.state.write_state", lambda _r, *, pipeline, head=None: calls.append(("write", str(head)))
        )
        return calls

    def test_reindex_keeps_the_pinned_head(self, recorded):
        layers.run_reindex("/r", layers.LlmTarget("t", "m"), ai_target="neutral")
        assert recorded == [("write", "pinned123")]

    def test_remember_keeps_the_pinned_head(self, recorded, monkeypatch):
        monkeypatch.setattr(layers.repo_index, "load_index", lambda _r: {})
        monkeypatch.setattr(layers.repo_memory, "add_entry", lambda *_a, **_k: {"kind": "fact", "text": "x"})
        layers.run_remember(
            "/r", layers.LlmTarget("t", "m"), ai_target="neutral", text="x", kind="fact", source="manual"
        )
        assert recorded == [("write", "pinned123")]
