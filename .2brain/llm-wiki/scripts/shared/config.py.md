---
source: scripts/shared/config.py
source_sha256: 7094df1a5ba7869fb509d443e259090a00940c6b34272580f9119732b95fc06b
context_sha256: 1d9dc5451557540d12fade0cf8a5b768f91c4a3c2a791429a96adcc0c3ce4b4f
generated_at: 2026-12-09T00:14:10.611462+00:00
model: claude-code:claude-sonnet-5-5
---

# scripts/shared/config.py

## Purpose
Central configuration module. Every setting comes from environment variables, loaded from `.env` via `python-dotenv` when it is installed (host runs) and injected by `docker-compose.yml` inside Docker. It also holds the path and naming constants that define what 2brain generates inside a target repository.

## Key elements
- **`PRESETS`** – dict built from all `PRESET_*` env vars whose value contains `:`. For example, `PRESET_DEEP=openai:gpt-4o` becomes `PRESETS["deep"] = ("openai", "gpt-4o")`. Names and providers are lowercased, and the value is split on the first colon only.
- **`DEFAULT_PRESET`, `PROVIDER`, `MODEL`** – the default preset name (`fast` unless overridden) and the provider/model resolved from it. If the preset isn't defined, they fall back to `("ollama", "qwen3:8b")`.
- **`OLLAMA_URL`, `OLLAMA_NUM_CTX`, `OLLAMA_TIMEOUT`** – the Ollama base URL with any trailing `/` and `/v1` stripped, a context size (default 32768), and a timeout (default 600 s).
- **`CLAUDE_CODE_TIMEOUT`, `COPILOT_CLI_TIMEOUT`** – timeouts (default 600 s) for the `claude -p` and `copilot -p` CLI calls.
- **`VAULT_PATH`, `FOLDERS`** – vault root (default `vault` next to the parent directory of `shared/`) and the fixed folder list: Inbox, Guides, Troubleshooting, Projects, Reference.
- **`MODELS_PATH`, `AUDIO_EXTENSIONS`** – model file directory (default: a `.models` directory in the user's home) and the set of recognised audio/video extensions.
- **Generated-path constants** (relative to the target repo root):
  - `OUT_DIR` (`.2brain`)
  - `SCOPE_FILE` (`.2brainignore`)
  - `STATE_FILE` (`.2brain-state.json`)
  - `GRAPHIFY_OUT`
  - `GRAPH_JSON`
  - `LLM_WIKI_DIR`
  - `MODULES_DIR`
  - `ARCH_DIR`
  - `MAP_DIR`
- **`FLOORPLAN_CACHE_DIR`** – cache location for pinned third-party downloads (default `/floorplan`).
- **`GENERATED_DIR_PREFIXES`, `GENERATED_FILES`** – the single source of truth for what counts as generated: `.2brain/`, `.cursor/`, `.codeboarding/`, plus files such as `CLAUDE.md` and `.gitignore` that carry a managed block.
- **`GRAPHIFY_IGNORE_DIRS`** – directories graphify must not ingest as source (`OUT_DIR`, `.codeboarding`).

## Relationships
The listed neighbors (`scripts/brain/readers.py`, `scripts/main.py`, `scripts/models.py`, `scripts/repo/llm_wiki.py`, `scripts/repo/state.py`, `scripts/repo/vault.py`, `scripts/shared/providers.py`) are linked to this file in the dependency graph. The file itself shows only some of the consumer relationships:
- `providers.py` calls Ollama's native `/api/generate` endpoint, which is why `OLLAMA_URL` has `/v1` stripped.
- The git staleness pathspecs, `_is_generated_path()` and the wiki's documentable-file filter derive from `GENERATED_DIR_PREFIXES` and `GENERATED_FILES`.

The file does not show how the other neighbors use it.

## Notes
- `.env` stores `OLLAMA_BASE_URL` with `/v1`, because graphify's OpenAI-compatible client needs it. This module strips it for the native API, since `/v1/api/generate` would return 404.
- The basename of `GRAPHIFY_OUT` must stay `graphify-out`. graphify skips that basename when scanning, so a name like `graph` would drop every `graph/` directory in the target repo.
- `SCOPE_FILE` and `STATE_FILE` are not derived from `OUT_DIR`, so renaming `OUT_DIR` means renaming them by hand.
- `.claude/` is deliberately not in `GENERATED_DIR_PREFIXES`, so edits there count as real repo changes. `.2brainignore` is deliberately not in `GENERATED_FILES`, because a scope change is a reason to re-run the wiki.
- The module executes at import time: it parses env vars, and `int()` raises `ValueError` on a non-numeric timeout or context size.
- The `.env` file is looked up in the parent directory of `shared/`, using `Path(__file__).resolve().parent.parent / ".env"`.
