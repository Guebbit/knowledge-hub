---
source: tests/test_preflight.py
source_sha256: f2d9c430609e144cbd36ae9f6fcfa3a2a0235fdba20db598978a841e8ef80ba8
context_sha256: 7b85dbeab60d8d4d2baa676725448a2aed3951f173256f10aa3485a34654e0b7
generated_at: 2026-12-09T00:20:01.973762+00:00
model: claude-code:claude-sonnet-5-5
---

# tests/test_preflight.py

## Purpose
Tests the credential preflight, which the module docstring calls "the only place that prompts", and the state-file readers in `repo.state` that fail loudly on corruption. It pins down when a target is kept, when it falls back to a local model, and when the process exits. It also checks that the state readers handle missing or corrupt files as intended.

## Key elements
- **`_CLOUD` / `_LOCAL`**: `LlmTarget` constants (`openai/gpt-4o` and `ollama/small`) used as inputs and expected outputs.
- **`no_keys` (autouse fixture)**: removes `OPENAI_API_KEY` and `ANTHROPIC_API_KEY` from the environment. It also patches `cli.local_fallback_target` to return `_LOCAL`.
- **`TestPreflightCredentials`**:
  - A target whose credential is set is returned unchanged.
  - A local target needs no credential.
  - When stdin is not a TTY, it falls back to the local target. `input` is patched to fail the test if it is called.
  - On a TTY, answering `""`, `"y"` or `"YES"` falls back to local.
  - On a TTY, answering `"n"` raises `SystemExit` and writes a message mentioning `OPENAI_API_KEY` to stderr.
  - `shared.providers` source text must not contain `input(` or `isatty`. This is a source-scan guard against prompting in that module.
- **`TestReadState`**:
  - `read_state` returns `None` for a missing state and prints "state not found" to stdout.
  - `read_state` raises `UserError` ("invalid state file") for malformed JSON in `.2brain/.2brain-state.json`.
  - `load_state` returns `None` without printing anything for a missing file, a JSON list (`[1, 2]`) and malformed JSON.

## Relationships
- `scripts/shared/providers.py`: supplies `LlmTarget`. Its source is read as text to assert it never prompts.
- `scripts/shared/utils.py`: supplies `UserError`, the exception expected from `read_state`.
- `scripts/repo.py`: the `repo` package's `state` module (`read_state`, `load_state`) is imported here. The listed neighbor is `scripts/repo.py`, so the exact module layout is not shown in this file.
- `tests/test_cli_commands.py`: a related test module. This file shows no direct interaction with it.

## Notes
- Tests patch `isatty` on stdin and `builtins.input` to simulate interactive and piped sessions.
- The state file is expected at `<root>/.2brain/.2brain-state.json`.
- `read_state` is the loud reader (prints a message or raises). `load_state` is the silent one and returns `None` for every bad shape.
