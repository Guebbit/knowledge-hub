---
source: tests/test_model_size.py
source_sha256: 4dbc5c352420d3bcbaa892da17ef60dc3e05d0084ac86571915eb099091be7fe
context_sha256: 766ed3f09c854d841a83c0a6248711477a4dcaa72d889bd97e4c52983cbdee80
generated_at: 2026-12-09T00:19:17.926056+00:00
model: claude-code:claude-sonnet-5-5
---

# tests/test_model_size.py

## Purpose
Pytest suite for `shared.model_size`. It checks that a model's parameter count is read correctly from its name, and that small local models are flagged as "weak" and get a warning.

## Key elements
- `test_parses_the_size_named_in_the_model` — parametrized check of `parse_param_billions`. It covers these cases:
  - plain sizes such as `qwen3:8b` (8.0) and `deepseek-r1:1.5b` (1.5);
  - uppercase `B`, as in `some-model-7B`;
  - sizes followed by quantization or instruct suffixes, such as `gemma3:27b-it-q4_K_M`;
  - mixture-of-experts names, where `qwen3:30b-a3b` gives 30.0 (the active-parameter suffix is ignored) and `mixtral:8x7b` gives 56.0 (8 × 7).
- `test_names_without_a_size_have_none` — `parse_param_billions` returns `None` for `phi3:mini`, `gpt-4o`, `claude-sonnet-5-5`, `qwen3`, `llama3.1` and `model-8bit`.
- `TestIsWeakModel` — tests `is_weak_model`:
  - Local (`ollama`) models of 8B, 7B, 0.5B and 3B are weak.
  - 14B, 27B and 70B are not weak, so the floor sits at 14B.
  - A local model whose size can't be parsed (`phi3:mini`) is not flagged.
  - A hosted (`anthropic`) model is never flagged, even when its name contains `3b`.
- `TestWeakModelWarning` — tests `weak_model_warning`:
  - For `qwen3:8b` it returns text containing the model name and `"14B+"`.
  - For a strong local model or a hosted model it returns `None`.

## Relationships
- `scripts/shared/model_size.py` — the code under test. The tests import `is_weak_model`, `parse_param_billions` and `weak_model_warning` from it.
- `scripts/shared/providers.py` — supplies `LlmTarget`. The tests build targets as `LlmTarget(provider, model)`, for example `LlmTarget("ollama", "qwen3:8b")`. The provider value decides whether a model counts as local or hosted.

## Notes
- Weakness is judged from the provider and the name alone. A hosted provider is exempt regardless of any size in its name, and a local name with no parseable size is never flagged.
- `model-8bit` returns `None`, which shows that a bare `8bit` is not read as 8B.
