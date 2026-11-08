"""Provider dispatch: the target travels with each call, and a missing credential falls back locally."""

from __future__ import annotations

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


@pytest.mark.parametrize("provider", ["anthropic", "openai", "copilot-cli"])
def test_credential_problem_reports_a_missing_key(monkeypatch, provider):
    for key in ("ANTHROPIC_API_KEY", "OPENAI_API_KEY", "COPILOT_GITHUB_TOKEN", "GH_TOKEN", "GITHUB_TOKEN"):
        monkeypatch.delenv(key, raising=False)
    assert providers.credential_problem(provider)


def test_credential_problem_is_none_once_the_key_is_set(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
    assert providers.credential_problem("openai") is None


def test_providers_without_credentials_never_report_a_problem():
    assert providers.credential_problem("ollama") is None
    assert providers.credential_problem("claude-code") is None
