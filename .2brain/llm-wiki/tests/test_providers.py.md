---
source: tests/test_providers.py
generated_at: 2026-12-09T00:20:14.279915+00:00
model: claude-code:claude-sonnet-5-5
---

# tests/test_providers.py

## Purpose
Pytest suite for `scripts/shared/providers.py`. It checks that LLM dispatch sends each call to the adapter named by the `LlmTarget` passed in and returns that target with the text. It also checks that a `MissingCredential` triggers a local fallback, that credential checks behave correctly per provider, and that the `claude` CLI adapter reports failures clearly.

## Key elements
- `test_dispatch_uses_the_given_target_and_returns_it`: registers a fake adapter in `providers._ADAPTERS`. It asserts that `call_llm` passes `(prompt, model)` to that adapter and returns `(text, target)`.
- `test_missing_credential_falls_back_and_returns_the_fallback`: a "cloud" adapter raises `MissingCredential`. `local_fallback_target` is patched to return an `ollama` target. The test asserts the local result and the fallback target come back.
- `test_other_llm_errors_are_not_swallowed`: a plain `LlmError` propagates out of `call_llm`.
- `test_credential_problem_*`: `credential_problem(provider)` returns a truthy value when the key is missing. This is parametrized over `anthropic`, `openai`, `copilot-cli` and `claude-code`, with the relevant env vars cleared. It returns `None` once `OPENAI_API_KEY` is set. It returns `None` for `ollama`, and for `claude-code` once `CLAUDE_CODE_OAUTH_TOKEN` is set.
- `_fake_claude_run(monkeypatch, *, returncode, stdout, stderr="")`: helper that replaces `providers.subprocess.run` with a fixed `CompletedProcess`.
- `test_claude_*` tests exercise `providers._call_claude_code`:
  - A failure message includes the JSON `result`, `api_error_status: 401`, and the stderr text.
  - `is_error: true` with exit code 0 still raises `LlmError`.
  - Non-JSON stdout is kept as raw text in the error.
  - Success returns the `result` string.

## Relationships
Everything under test comes from `scripts/shared/providers.py`: `LlmTarget`, `MissingCredential`, `LlmError`, `call_llm`, `credential_problem`, `local_fallback_target`, `_call_claude_code`, and the `_ADAPTERS` registry. The tests import that module as `shared.providers`. They patch its internals directly: `_ADAPTERS`, `local_fallback_target`, and the `subprocess` module it uses.

## Notes
- The tests depend on private names (`_ADAPTERS`, `_call_claude_code`), so renaming them breaks the tests.
- Adapters are callables with the signature `(prompt, model)`.
- The `claude-code` provider authenticates through `CLAUDE_CODE_OAUTH_TOKEN`.
- The tests use `monkeypatch` throughout and make no real subprocess or network calls.
