---
source: docker-compose.windows.yml
source_sha256: 3b5a9b3d0c0fb41562b462b424bdf5fe19c08601f60a48ef00d4838ee4c4974b
context_sha256: d38be745d8f61e88587b1eaca5797ce1f0c8fef825887cc30b4dfab30e9def95
generated_at: 2026-12-09T00:02:57.396362+00:00
model: claude-code:claude-sonnet-5-5
---

# docker-compose.windows.yml

## Purpose
A standalone, CPU-only Docker Compose definition of the knowledge-hub (2brain) stack for Windows hosts without an NVIDIA GPU. It is a full replacement for `docker-compose.yml`, not an override. Compose appends list fields such as `devices` and `volumes` across files, so an override couldn't remove the base file's GPU request or Linux bind mount.

## Key elements
- **`ollama` service**: runs `ollama/ollama:latest`.
  - Publishes `${OLLAMA_PORT:-11434}`.
  - Sets `OLLAMA_KEEP_ALIVE` (default `30m`) and `OLLAMA_CONTEXT_LENGTH`. The context length is read from `OLLAMA_NUM_CTX` in `.env` (default `8192`), because the Ollama server ignores `OLLAMA_NUM_CTX` itself.
  - Resource limits come from `OLLAMA_MEM_LIMIT` (24g), `OLLAMA_SHM_SIZE` (8g) and `OLLAMA_CPUS` (8.0).
  - Uses `stop_signal: SIGKILL` with a 5s grace period.
  - Restarts `unless-stopped`.
  - The healthcheck runs `ollama --version`.
- **`scripts` service**: built from `Dockerfile.scripts` and tagged `knowledge-hub-scripts:latest`.
  - It has no persistent container. It is meant to be run with `docker compose run --rm scripts ...`.
  - It mounts the local `vault` directory (rw), the local `scripts` directory (ro) and the local `graphify/providers.json` (ro) into the container.
  - That `providers.json` is a custom graphify provider that forces Ollama JSON mode.
  - It loads the whole `.env` via `env_file`.
  - It fixes `VAULT_PATH=/vault`, `OLLAMA_BASE_URL` (default `http://ollama:11434/v1`) and `OLLAMA_API_KEY` (default `local`).
  - It passes through `REPO_NONINTERACTIVE`.
  - It `depends_on` `ollama`.
- **`ollama-models` volume**: a local named volume holding the Ollama model store inside the `ollama` container. Models survive `down` and image rebuilds.

## Relationships
- **`docker-compose.yml`**: the Linux/GPU counterpart. This file is used instead of it, never merged with it. It drops the NVIDIA device request and the `nvidia-smi` healthcheck. It replaces the Linux host bind mount for Ollama models with a named volume. It also omits the host models mount used for Whisper.

## Notes
- Run it explicitly with `docker compose -f docker-compose.windows.yml <cmd>`, or through the `2brain.ps1` wrapper mentioned in the file's comments. That wrapper mounts the target repo at `/target-repo` and forwards shell `PRESET_*`/`REPO_*` overrides with `-e NAME`, because `env_file` doesn't pick those up.
- Configuration lives in `.env`: the `PRESET_*` and `REPO_PRESET_*` variables and `OLLAMA_*` values. `CLAUDE_CODE_OAUTH_TOKEN` arrives through `env_file`, so claude-code presets work as on Linux. Edit `.env` rather than this file to add presets.
- The `ollama` service has no GPU, so inference runs on CPU. Defaults of 24g memory and 8 CPUs may need lowering on smaller machines.
- `REPO_NONINTERACTIVE=1` makes every question take its documented default.
