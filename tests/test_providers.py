"""Provider dispatch: the target travels with each call, and a missing credential falls back locally."""

from __future__ import annotations

import subprocess

import pytest

from shared import providers
from shared.providers import LlmTarget, MissingCredential, call_llm


def test_dispatch_uses_the_given_target_and_returns_it(monkeypatch):
    seen = []
    monkeypatch.setitem(providers._ADAPTERS, "fake", lambda prompt, model: seen.append((prompt, model)) or "ok")

    text, used = call_llm("hi", LlmTarget("fake", "m1"))

    assert (text, used) == ("ok", LlmTarget("fake", "m1"))
    assert seen == [("hi", "m1")]


def test_missing_credential_falls_back_and_returns_the_fallback(monkeypatch):
    def cloud(prompt, model):
        raise MissingCredential("no key")

    monkeypatch.setitem(providers._ADAPTERS, "cloud", cloud)
    monkeypatch.setitem(providers._ADAPTERS, "ollama", lambda prompt, model: f"local:{model}")
    monkeypatch.setattr(providers, "local_fallback_target", lambda: LlmTarget("ollama", "small"))

    text, used = call_llm("hi", LlmTarget("cloud", "big"))

    assert text == "local:small"
    assert used == LlmTarget("ollama", "small")


def test_other_llm_errors_are_not_swallowed(monkeypatch):
    def broken(prompt, model):
        raise providers.LlmError("boom")

    monkeypatch.setitem(providers._ADAPTERS, "broken", broken)
    with pytest.raises(providers.LlmError):
        call_llm("hi", LlmTarget("broken", "m"))


@pytest.mark.parametrize("provider", ["anthropic", "openai", "copilot-cli", "claude-code"])
def test_credential_problem_reports_a_missing_key(monkeypatch, provider):
    for key in (
        "ANTHROPIC_API_KEY", "OPENAI_API_KEY", "COPILOT_GITHUB_TOKEN", "GH_TOKEN", "GITHUB_TOKEN",
        "CLAUDE_CODE_OAUTH_TOKEN",
    ):
        monkeypatch.delenv(key, raising=False)
    assert providers.credential_problem(provider)


def test_credential_problem_is_none_once_the_key_is_set(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
    assert providers.credential_problem("openai") is None


def test_providers_without_credentials_never_report_a_problem():
    assert providers.credential_problem("ollama") is None


def test_claude_code_is_ready_once_the_oauth_token_is_set(monkeypatch):
    monkeypatch.setenv("CLAUDE_CODE_OAUTH_TOKEN", "sk-ant-oat01-test")
    assert providers.credential_problem("claude-code") is None


def _fake_claude_run(monkeypatch, *, returncode: int, stdout: str, stderr: str = "") -> None:
    """Replaces the `claude` subprocess with a fixed result."""

    def fake_run(cmd, **_kwargs):
        return subprocess.CompletedProcess(cmd, returncode, stdout=stdout, stderr=stderr)

    monkeypatch.setattr(providers.subprocess, "run", fake_run)


def test_claude_failure_reports_the_json_result_not_just_stderr(monkeypatch):
    _fake_claude_run(
        monkeypatch,
        returncode=1,
        stdout='{"is_error": true, "result": "OAuth token has expired", "api_error_status": 401}',
        stderr='[claude-code:unrecognized_model] {"model":"claude-sonnet-5-5"}',
    )

    with pytest.raises(providers.LlmError) as exc:
        providers._call_claude_code("hi", "claude-sonnet-5-5")

    message = str(exc.value)
    assert "OAuth token has expired" in message
    assert "api_error_status: 401" in message
    assert "unrecognized_model" in message


def test_claude_is_error_with_exit_zero_still_fails(monkeypatch):
    _fake_claude_run(monkeypatch, returncode=0, stdout='{"is_error": true, "result": "usage limit reached"}')

    with pytest.raises(providers.LlmError, match="usage limit reached"):
        providers._call_claude_code("hi", "sonnet")


def test_claude_failure_with_non_json_stdout_keeps_the_raw_text(monkeypatch):
    _fake_claude_run(monkeypatch, returncode=1, stdout="Invalid API key")

    with pytest.raises(providers.LlmError, match="Invalid API key"):
        providers._call_claude_code("hi", "sonnet")


def test_claude_success_returns_the_result(monkeypatch):
    _fake_claude_run(monkeypatch, returncode=0, stdout='{"is_error": false, "result": "OK"}', stderr="warning")

    assert providers._call_claude_code("hi", "sonnet") == "OK"
