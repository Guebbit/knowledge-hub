---
source: scripts/shared/providers.py
generated_at: 2026-12-09T00:14:42.713480+00:00
model: claude-code:claude-sonnet-5-5
---

# scripts/shared/providers.py

## Purpose
LLM provider adapters. It gives the rest of the codebase one public entry point, `call_llm()`, which sends a prompt to whichever provider and model a caller names. It also handles falling back to a local model when a cloud credential is missing. No module-level state is read or written, so different layers can run on different models in the same process.

## Key elements
- `LlmTarget` is a frozen dataclass of `(provider, model)`. A fallback is a new value, not a mutation.
- `LlmError` subclasses `UserError` and is raised for failures the user should read about: missing CLI, bad exit, timeout. `MissingCredential` subclasses `LlmError` and carries the user-facing reason.
- `call_llm(prompt, target)` looks up the adapter in `_ADAPTERS` and defaults to `_call_ollama` for unknown providers. It returns `(response, target_actually_used)`. On `MissingCredential` it prints a warning, switches to the fallback target, and retries once. Callers should reuse the returned target.
- `credential_problem(provider)` returns the help text if the provider's required env vars are all empty, otherwise `None`. It uses `_CREDENTIAL_ENV_KEYS` and `_CREDENTIAL_HELP`, which cover `anthropic`, `openai`, `copilot-cli` and `claude-code`.
- `local_fallback_target()` returns the `fast` entry from the presets in `scripts/shared/config.py`, or `ollama:qwen3:8b` if there is none. `_fallback_target(reason)` just calls it. It is kept separate so the policy can change, for example to prompt at the CLI (`confirm_fallback` in `scripts/shared/cli.py`).
- `_require_credential(provider)` raises `MissingCredential` when `credential_problem` returns something.
- Adapters, all with the signature `(prompt, model) -> str`:
  - `_call_ollama` POSTs to `{OLLAMA_URL}/api/generate` with `stream=False` and `num_ctx=OLLAMA_NUM_CTX`. It converts connection and HTTP errors into `LlmError`.
  - `_call_anthropic` uses the `anthropic` SDK and returns `content[0].text`.
  - `_call_openai` uses the `openai` SDK. It honors `OPENAI_BASE_URL`, so any OpenAI-compatible server works.
  - `_call_claude_code` shells out to `claude -p ... --output-format json`.
  - `_call_copilot_cli` is cut off in the visible source. Its docstring says it routes through the `copilot` CLI using the Copilot token env vars.
- `_run_cli` wraps `subprocess.run`. It turns a missing binary or a timeout into `LlmError` and leaves exit-code handling to each adapter.
- `_parse_claude_json` and `_claude_failure_detail` parse the `claude` JSON envelope. They build an error message from the envelope's `result`, `api_error_status`, and stderr.
- `_MAX_TOKENS = 4096` is the response cap that the Anthropic and OpenAI adapters share.
- `_ADAPTERS` is the dispatch dict. The module docstring says it is defined at the bottom of the file.

## Relationships
- It imports timeouts and Ollama settings from `scripts/shared/config.py` (`CLAUDE_CODE_TIMEOUT`, `COPILOT_CLI_TIMEOUT`, `OLLAMA_NUM_CTX`, `OLLAMA_TIMEOUT`, `OLLAMA_URL`) and reads its presets to pick the fallback target.
- It imports `UserError` from `scripts/shared/utils.py` as the base of `LlmError`.
- `scripts/shared/cli.py` is referenced in a comment as the place for fallback confirmation (`confirm_fallback`).
- The other listed neighbors are not visible in the shown content. Their link to this file is the dependency graph, and it is presumably `call_llm` / `LlmTarget` usage.
- The `scripts_shared_providers_py_completedprocess` graph node corresponds to the `subprocess.CompletedProcess` type used by `_run_cli` and `_claude_failure_detail`.

## Notes
- To add a provider, write a `_call_X` function, add it to `_ADAPTERS`, and select it with a preset such as `PRESET_X=yourprovider:some-model`.
- Unknown provider names do not raise an error. They silently route to Ollama.
- `anthropic` and `openai` are imported lazily, so a missing package only matters when that provider is used.
- Fallback happens at most once per `call_llm` call, and only for `MissingCredential`. If the fallback adapter fails, its error propagates.
- Copilot needs a `gho_` token or a fine-grained PAT with "Copilot Requests". Classic `ghp_` tokens are not accepted. The source comments point to a token setup doc.
- `claude-code` uses `CLAUDE_CODE_OAUTH_TOKEN` and bills against the Claude subscription, not the API. It starts a new process per call, so it is slower than the API.
- `_claude_failure_detail` reads both stdout and stderr because in JSON mode the real error is in the stdout envelope. Stderr may hold only a harmless warning.
