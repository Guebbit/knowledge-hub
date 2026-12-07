"""`all` ends with the map: a map failure keeps every other layer and only changes the exit code."""

from __future__ import annotations

import pytest

from repo import commands
from repo.options import RunOptions
from shared.providers import LlmTarget
from shared.utils import UserError

# One target for every layer; the layers themselves are replaced below.
_TARGET = LlmTarget("ollama", "m")

# Options for a plain run; nothing here is read by the replaced layers.
_OPTIONS = RunOptions(ai_target="none", force_all=False, plan_only=False, mirror_vault=False, mirror_explicit=False)


@pytest.fixture
def steps(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Replace every layer with a recorder; return the list of steps run, in order."""
    ran: list[str] = []
    monkeypatch.setattr(commands, "graph_baseline_exists", lambda _repo: False)
    monkeypatch.setattr(commands, "run_graph", lambda *_a, **_k: ran.append("graph"))
    monkeypatch.setattr(commands, "run_wiki", lambda *_a, **_k: ran.append("wiki"))
    monkeypatch.setattr(commands, "run_arch", lambda *_a, **_k: ran.append("arch"))
    monkeypatch.setattr(commands, "run_map", lambda _repo: ran.append("map"))
    monkeypatch.setattr(commands, "offer_hook", lambda _repo: None)
    monkeypatch.setattr(commands, "repo_display_name", lambda _repo: "repo")
    monkeypatch.setattr(commands, "print_summary", lambda _title: ran.append("summary"))
    return ran


def _run_all(*, build_map: bool) -> int:
    """`run_all` on a dummy repo with the shared target and options."""
    targets = commands.LayerTargets(graph=_TARGET, wiki=_TARGET, arch=_TARGET)
    return commands.run_all("/repo", targets, _OPTIONS, scope=None, build_map=build_map)


def test_map_runs_after_the_three_layers(steps):
    assert _run_all(build_map=True) == 0
    assert steps == ["graph", "wiki", "arch", "map", "summary"]


def test_no_map_skips_only_the_map(steps):
    assert _run_all(build_map=False) == 0
    assert steps == ["graph", "wiki", "arch", "summary"]


def test_map_failure_still_prints_the_summary_and_exits_non_zero(steps, monkeypatch, capsys):
    def failing_map(_repo: str) -> None:
        raise UserError("node is not installed")

    monkeypatch.setattr(commands, "run_map", failing_map)
    assert _run_all(build_map=True) == 1
    assert steps == ["graph", "wiki", "arch", "summary"]
    assert "map step failed: node is not installed" in capsys.readouterr().out


@pytest.mark.parametrize(
    ("build_map", "error", "expected"),
    [(False, None, "skipped"), (True, "boom", "FAILED"), (True, None, "index.html")],
)
def test_summary_row_says_what_happened_to_the_map(build_map, error, expected):
    assert expected in commands._map_status(build_map, error)
