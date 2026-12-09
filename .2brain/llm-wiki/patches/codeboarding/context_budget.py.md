---
source: patches/codeboarding/context_budget.py
source_sha256: 84c193f0d14f9e8ae8dd75966ab48f177028951a25771b039222580555660431
context_sha256: 70dbb3ca0e2636fd4ee5cbc78a0d656a52ed5277610e7355c25ca3218f54d0a5
generated_at: 2026-12-09T00:03:50.958917+00:00
model: claude-code:claude-sonnet-5-5
---

# patches/codeboarding/context_budget.py

## Purpose
A 2brain patch for CodeBoarding's ReAct agent loop. It keeps the conversation inside the model's real context window (for example a local Ollama server, which is typically 32k). Without it, tool results accumulate until Ollama silently drops the oldest tokens, including the system prompt and the task. The turn then comes back empty or as a 500, and CodeBoarding retries the whole component. The file is installed into CodeBoarding's venv as `codeboarding_context_budget` by `patches/codeboarding/apply.py` and wired in as a `create_agent` middleware.

## Key elements
- **`ContextBudgetMiddleware`** (`AgentMiddleware` subclass, `name = "context_budget"`). Its `wrap_tool_call` does the following:
  - If no window is configured, it passes straight through to the handler.
  - It computes `limit = window * stop_fraction` and `room = (limit - used) // siblings`, where `siblings` is the number of tool calls in the current AI turn.
  - If `room < MIN_USEFUL_TOKENS` (256), it skips the tool and returns a `ToolMessage` containing `STOP_MESSAGE`, which tells the model to finish its answer.
  - Otherwise it runs the tool. If the string result is estimated to cost more than `room`, it truncates the result and appends `TRUNCATION_NOTE`. Non-`ToolMessage` or non-string results are returned unchanged.
- **`context_window()`** reads `CODEBOARDING_CONTEXT_WINDOW`. It returns `None` if the variable is unset, not an integer, or not positive. A non-integer value also logs a warning.
- **`stop_fraction()`** reads `CODEBOARDING_CONTEXT_STOP_FRACTION`. The default is 0.8, and the value is clamped to 0.1–1.0. An invalid value falls back to the default with a warning.
- **`conversation_usage(messages)`** returns `(tokens_used, tool_calls_in_current_turn)`.
  - It uses the last `AIMessage`'s `usage_metadata` (`input_tokens + output_tokens`) when available.
  - Otherwise it falls back to a character-based estimate over all messages.
- **`estimate_tokens(text)`** estimates tokens as `len / CHARS_PER_TOKEN`, with a minimum of 1. `CHARS_PER_TOKEN` is 3.5, deliberately pessimistic.
- **`_message_chars`** counts the characters in a message's content, whether it is a string, a list, or something else.
- **Constants:** `ENV_WINDOW`, `ENV_STOP_FRACTION`, `DEFAULT_STOP_FRACTION`, `CHARS_PER_TOKEN`, `MIN_USEFUL_TOKENS`, `STOP_MESSAGE`, `TRUNCATION_NOTE`.

## Relationships
- **`AgentMiddleware`**: the base class of `ContextBudgetMiddleware`.
- **`ToolCallRequest`**: the request type passed to `wrap_tool_call`. The middleware reads the message history and the tool call's name and id from it.
- **`BaseMessage`**: the type used for message sizing and history inspection in `_message_chars` and `conversation_usage`. The file also uses `AIMessage` (for `usage_metadata` and `tool_calls`) and `ToolMessage` (the stop reply and the type of result that gets truncated).

## Notes
- With no `CODEBOARDING_CONTEXT_WINDOW`, the middleware does nothing, so cloud presets and stock behaviour are unaffected.
- The window variable is set outside this file, from `OLLAMA_NUM_CTX` or `REPO_ARCH_CONTEXT_TOKENS`, per the module docstring.
- The middleware holds no mutable state. Everything is derived from the message history in the request state, so one instance is safe to share across concurrent agents.
- Sibling tool calls in the same turn run before any of their results reach the state. For that reason each call only gets an equal share of the remaining room.
- If the request state is not a dict, the history is treated as empty.
- Truncation keeps `max(0, int(room * 3.5) - len(TRUNCATION_NOTE))` characters of the result, then appends the note.
