---
source: scripts/ollama.sh
source_sha256: 87af3a10cf15cb39bd787b9870f4da399a70e7266d5a18a56dc59fa45b1258e2
context_sha256: 1db6f1e92515af6467e76d17917651897685b578d8c480dda6db78731674b2a0
generated_at: 2026-12-09T00:06:16.073607+00:00
model: claude-code:claude-sonnet-5-5
---

# scripts/ollama.sh

## Purpose
A host-side management script for an Ollama server that runs in a container (Docker by default, or whatever `CONTAINER_ENGINE` names). It installs a host `ollama` command that forwards into the container, updates the image, repairs NVIDIA GPU access, and reports status. Models are stored in the host user's Ollama data directory, and the script never deletes them.

## Key elements
- **Setup**: `ROOT` is the repo root, one level above `scripts/`. If a `.env` file exists at the repo root, it is sourced and exported. `ENGINE` is `${CONTAINER_ENGINE:-docker}`. `SERVICE` is `ollama`, and `SHIM` is the `ollama` file in the user's local bin directory.
- `compose()`: runs `$ENGINE compose` from `$ROOT`, filters out lines starting with `>>>>`, and always returns success.
- `container_name()`: finds the running container whose name ends in `_ollama_1` or `-ollama-1`.
- `cmd_install`:
  - Aborts with removal instructions if a different host `ollama` is already on `PATH`.
  - Otherwise writes a shim script to the `SHIM` path and makes it executable.
  - The shim starts the container with `compose up -d ollama` if it isn't running, and waits up to about 30 seconds for it.
  - The shim then runs `docker exec` (with `-it` only when stdin and stdout are TTYs) to run `ollama "$@"` in the container.
  - After writing the shim, the command warns if the local bin directory is not on `PATH` and runs `--version` through the shim.
- `cmd_update`: pulls `docker.io/ollama/ollama:latest`, recreates the service with `--force-recreate`, prints the version, and prunes old images with `image prune -f`.
- `cmd_fix_gpu`: requires `nvidia-ctk`, regenerates `/etc/cdi/nvidia.yaml` with `sudo`, recreates the container, and prints the GPU name from `nvidia-smi`.
- `cmd_status`: prints the container name, server version, the host `ollama` path, GPU name and memory used, and the model list (name and size). It exits 1 if the container isn't running.
- **Dispatcher**: a `case` on `$1` handles `install`, `update`, `fix-gpu` and `status`. Anything else prints the header comment (lines 2–9) as usage and exits 1.

## Relationships
No graph neighbors. The script depends on the following:
- A compose project at the repo root that defines an `ollama` service. The compose file is not shown here.
- An optional `.env` file at the repo root, for `CONTAINER_ENGINE`.
- The host tools `docker` (or the configured engine), `nvidia-ctk` and `sudo`.

## Notes
- `$ROOT` and `$ENGINE` are baked into the generated shim at install time. If the repo moves or the engine changes, rerun `install`.
- Because `compose()` ends in `|| true`, a failed `compose up` does not stop the script.
- `cmd_update` and `cmd_fix_gpu` use a fixed `sleep 3` before querying the container.
- `install` refuses to run if another `ollama` binary is on `PATH`. The printed cleanup command includes `sudo rm -rf` and `userdel ollama`, and the script only prints it. You run it yourself.
- `update` always pulls `:latest` from `docker.io`, whatever image the compose file specifies.
- Container lookup relies on the `_ollama_1` / `-ollama-1` naming convention. A custom `container_name` would break `update`, `fix-gpu` and `status`.
