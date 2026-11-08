"""Tests for shared.model_size: reading a model's size from its name and warning when it is small."""

from __future__ import annotations

import pytest

from shared.model_size import is_weak_model, parse_param_billions, weak_model_warning
from shared.providers import LlmTarget


@pytest.mark.parametrize(
    ("name", "billions"),
    [
        ("qwen3:8b", 8.0),
        ("qwen3:27b", 27.0),
        ("llama3.1:70b", 70.0),
        ("deepseek-r1:0.5b", 0.5),
        ("deepseek-r1:1.5b", 1.5),
        ("some-model-7B", 7.0),
        ("x-14b", 14.0),
        ("gemma3:27b-it-q4_K_M", 27.0),
        ("qwen3:30b-a3b", 30.0),
        ("mixtral:8x7b", 56.0),
    ],
)
def test_parses_the_size_named_in_the_model(name: str, billions: float):
    assert parse_param_billions(name) == billions


@pytest.mark.parametrize("name", ["phi3:mini", "gpt-4o", "claude-sonnet-5-5", "qwen3", "llama3.1", "model-8bit"])
def test_names_without_a_size_have_none(name: str):
    assert parse_param_billions(name) is None


class TestIsWeakModel:
    @pytest.mark.parametrize("model", ["qwen3:8b", "qwen3:7B", "deepseek-r1:0.5b", "llama3.2:3b-instruct"])
    def test_small_local_models_are_weak(self, model: str):
        assert is_weak_model(LlmTarget("ollama", model))

    @pytest.mark.parametrize("model", ["x-14b", "qwen3:27b", "llama3.1:70b"])
    def test_models_at_or_above_the_floor_are_not_weak(self, model: str):
        assert not is_weak_model(LlmTarget("ollama", model))

    def test_unparseable_local_name_is_not_flagged(self):
        assert not is_weak_model(LlmTarget("ollama", "phi3:mini"))

    def test_hosted_model_is_never_flagged_even_with_a_size_in_the_name(self):
        assert not is_weak_model(LlmTarget("anthropic", "some-model-3b"))


class TestWeakModelWarning:
    def test_warning_names_the_model_and_the_recommended_floor(self):
        text = weak_model_warning(LlmTarget("ollama", "qwen3:8b"))
        assert text is not None and "qwen3:8b" in text and "14B+" in text

    def test_no_warning_for_a_strong_or_hosted_model(self):
        assert weak_model_warning(LlmTarget("ollama", "qwen3:27b")) is None
        assert weak_model_warning(LlmTarget("anthropic", "claude-sonnet-5-5")) is None
