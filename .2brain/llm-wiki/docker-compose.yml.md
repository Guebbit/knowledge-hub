---
source: docker-compose.yml
generated_at: 2026-12-09T00:03:15.546959+00:00
model: claude-code:claude-sonnet-5-5
---

# docker-compose.yml

## Purpose
Defines the two-container stack for the knowledge-hub project on Linux with Podman or Docker. `ollama` is a GPU-backed local LLM server. `scripts` is an on-demand Python tool container that talks to it and to a mounted vault.

## Key elements
- **`ollama` service**
  - Uses the `ollama/ollama:latest` image and requests all NVIDIA GPUs through `devices: nvidia.com/gpu=all`, with `security_opt: label=disable`.
  - Publishes `${OLLAMA_PORT:-11434}` on the same port number on the host.
  - Sets `OLLAMA_NUM_THREADS` (default 1) and `OLLAMA_KEEP_ALIVE` (default 5m).
  - Maps `OLLAMA_NUM_CTX` (default 32000) to `OLLAMA_CONTEXT_LENGTH`, the variable the server actually reads.
  - Stops with `SIGKILL` and a 5s grace period.
  - Has a healthcheck that runs `nvidia-smi`, `restart: unless-stopped`, and resource caps `OLLAMA_MEM_LIMIT` (16g), `OLLAMA_SHM_SIZE` (8g) and `OLLAMA_CPUS` (8.0).
  - Mounts the host model cache (`.ollama` under the user's home, via `LINUX_USERNAME`) into the container's `.ollama` directory under root. The named volume `ollama-data` is mounted at the container's `.ollama-data` directory under root.
- **`scripts` service**
  - Is built from `Dockerfile.scripts` and tagged `localhost/knowledge-hub_scripts:latest`.
  - Is not a persistent container. It is run with `docker compose run --rm scripts python /scripts/main.py ...`, which the `2brain.sh` wrapper does automatically.
  - Mounts `./vault` at `/vault` (rw), `./scripts` at `/scripts` (ro), the host `.models` directory under the user's home at `/models`, and `./graphify/providers.json` at graphify's global config path inside the container (ro).
  - Passes environment variables for:
    - Paths: `VAULT_PATH` and `MODELS_PATH`.
    - Ollama connection: `OLLAMA_BASE_URL` (default `http://ollama:11434/v1`), `OLLAMA_API_KEY` and `OLLAMA_NUM_CTX`.
    - Model presets: `DEFAULT_PRESET` and `PRESET_FAST`, `PRESET_DEEP`, `PRESET_SONNET`, `PRESET_COPILOT`.
    - Provider credentials: Claude Code, Anthropic, OpenAI and Copilot tokens, models and timeouts.
    - Other settings: `WHISPER_MODEL` and the `REPO_*` options (graph/wiki/arch presets, arch timeouts and context tokens, AI target, stale threshold, wiki auto, non-interactive).
  - `depends_on: ollama`.
- **`ollama-data` volume**: a local-driver named volume.

## Relationships
- `scripts/main.py` is the entry point run inside the `scripts` container. The `./scripts` directory is mounted read-only into the container, and `main.py` reads the env vars above.
- `docker-compose.windows.yml` is the Windows counterpart. The comments say it loads the whole `.env` instead of listing variables, so new `PRESET_<NAME>` entries must be added by hand here but not there.
- `PLAN.md` is a graph neighbor. Nothing in this file's content shows how they interact.

## Notes
- `OLLAMA_NUM_CTX` must match between the two services. `scripts` uses it to size 2brain prompts to the server's real context window, and both default to 32000.
- `LINUX_USERNAME` has no default but is used in host mount paths, so it must be set in `.env`.
- Claude Code auth uses `CLAUDE_CODE_OAUTH_TOKEN` (from `claude setup-token`) instead of bind-mounting the host's Claude credentials file. The host CLI rotates that file on refresh and revokes the old token, which broke long runs with 401 errors.
- `OLLAMA_API_KEY` defaults to `local`. Graphify requires a non-empty value for non-localhost hosts, and Ollama ignores it.
- `providers.json` forces Ollama JSON mode through the OpenAI `response_format` field, so local models return graph JSON instead of prose.
- The resource limits are tuned for a machine with 32 GB RAM and 16 cores, and the context default for a 24 GB RTX 4090.
