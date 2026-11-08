"""Credential preflight (the only place that prompts) and the state-file readers that die on corruption."""

from __future__ import annotations

from pathlib import Path

import pytest

from repo import state
from shared import cli, providers
from shared.providers import LlmTarget
from shared.utils import UserError

_CLOUD = LlmTarget("openai", "gpt-4o")
_LOCAL = LlmTarget("ollama", "small")


@pytest.fixture(autouse=True)
def no_keys(monkeypatch):
    for key in ("OPENAI_API_KEY", "ANTHROPIC_API_KEY"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setattr(cli, "local_fallback_target", lambda: _LOCAL)


class TestPreflightCredentials:
    def test_a_target_with_its_credential_is_returned_unchanged(self, monkeypatch):
        monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
        assert cli.preflight_credentials(_CLOUD) == _CLOUD

    def test_local_targets_need_no_credential(self):
        assert cli.preflight_credentials(_LOCAL) == _LOCAL

    def test_non_interactive_falls_back_without_asking(self, monkeypatch):
        monkeypatch.setattr(cli.sys.stdin, "isatty", lambda: False)
        monkeypatch.setattr("builtins.input", lambda _: pytest.fail("must not prompt when piped"))
        assert cli.preflight_credentials(_CLOUD) == _LOCAL

    @pytest.mark.parametrize("answer", ["", "y", "YES"])
    def test_interactive_yes_or_enter_falls_back(self, monkeypatch, answer):
        monkeypatch.setattr(cli.sys.stdin, "isatty", lambda: True)
        monkeypatch.setattr("builtins.input", lambda _: answer)
        assert cli.preflight_credentials(_CLOUD) == _LOCAL

    def test_interactive_no_exits_with_the_reason(self, monkeypatch, capsys):
        monkeypatch.setattr(cli.sys.stdin, "isatty", lambda: True)
        monkeypatch.setattr("builtins.input", lambda _: "n")
        with pytest.raises(SystemExit):
            cli.preflight_credentials(_CLOUD)
        assert "OPENAI_API_KEY" in capsys.readouterr().err

    def test_providers_module_never_prompts(self):
        source = Path(providers.__file__).read_text(encoding="utf-8")
        assert "input(" not in source and "isatty" not in source


class TestReadState:
    def test_missing_state_is_none_and_says_so(self, tmp_path, capsys):
        assert state.read_state(str(tmp_path)) is None
        assert "state not found" in capsys.readouterr().out

    def test_corrupt_state_raises_a_user_error(self, tmp_path):
        path = tmp_path / ".2brain" / ".2brain-state.json"
        path.parent.mkdir()
        path.write_text("{nope")
        with pytest.raises(UserError, match="invalid state file"):
            state.read_state(str(tmp_path))

    def test_load_state_is_silent_for_every_bad_shape(self, tmp_path, capsys):
        path = tmp_path / ".2brain" / ".2brain-state.json"
        path.parent.mkdir()
        assert state.load_state(str(tmp_path)) is None
        path.write_text("[1, 2]")
        assert state.load_state(str(tmp_path)) is None
        path.write_text("{nope")
        assert state.load_state(str(tmp_path)) is None
        assert capsys.readouterr().out == ""
