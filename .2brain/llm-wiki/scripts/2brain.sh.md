---
source: scripts/2brain.sh
generated_at: 2026-12-09T00:05:05.749475+00:00
model: claude-code:claude-sonnet-5-5
---

# scripts/2brain.sh

## Purpose
Bash entry point for the `2brain` CLI (the "second-brain" tool of the knowledge-hub repo). It has two modes. **Note mode** writes structured Obsidian notes. **Repo mode** builds repository intelligence layers: graph, wiki, architecture and a visual map. The script only parses arguments and picks where to run. The work is done by Python (`main.py` for notes, `repo.py` for repo mode, both under the repo's `scripts/` directory), either in a container or on the host. It is meant to be aliased globally, as shown in its header comment (an `alias 2brain=...` pointing at this script inside a `knowledge-hub` checkout).

## Key elements
- **`--version` / `-v`**: scans all args and prints `knowledge-hub <version>`, read from the `version` line in the repo-root `pyproject.toml`, then exits.
- **`.env` loading**: sources the repo-root `.env` if present, then re-applies the caller's exported environment, so the caller's env wins and `.env` only fills unset variables.
- **`TTY_FLAGS`**: set to `-T` when stdin is not a terminal, so compose doesn't allocate a pty and prompts can't hang.
- **Note mode (`-q` / `--quick`)**:
  - Only recognised as the first argument.
  - Rewrites `--from-file` paths for the container. Files under `vault/` map to `/vault/`, files under `scripts/` map to `/scripts/`, and any other file gets a read-only `/input` bind-mount.
  - Runs `main.py` inside the container (container path `/scripts/main.py`) in the `scripts` compose service.
- **`COMMANDS`**: the known subcommands are `all graph check hook reindex query structure remember wiki arch map`.
- **`LOCAL_SAFE`**: `query check structure`. These are pure-stdlib local reads and run on the host by default.
- **Arg scan**:
  - Strips the wrapper-only flags `--host` and `--container`.
  - Treats a subcommand name as a subcommand only at position 0.
  - Takes the first real directory argument as the repo and replaces it with a `__REPO_PATH__` placeholder.
  - Defaults the repo to the current directory.
  - Defaults the subcommand to `all`.
- **`_host_python`**: returns the first interpreter that can `import repo` with `PYTHONPATH` set to the repo's `scripts/` directory. It tries the repo's `.venv/bin/python` first, then `python3`.
- **Mode selection**: `--host` / `--container` override the `REPO_MODE` env var (`auto|host|container`, default `auto`). In auto mode, local-safe commands run on the host and everything else in the container. The chosen mode is always printed.
- **Execution**:
  - Host mode: runs `repo.py` with `PYTHONPATH` and `FLOORPLAN_CACHE_DIR` set.
  - Container mode: runs `$ENGINE compose run --rm scripts python -u /scripts/repo.py ...`.
  - The repo is mounted read-write at `/target-repo` and the placeholder is rewritten to that path.
  - The Floorplan cache is mounted at `/floorplan`.
  - `REPO_HOST_PATH` is passed in so the map can print a host-openable URL.

## Relationships
No dependency-graph neighbours. At runtime it relies on files outside the graph: the `scripts` service in the repo-root compose file, the Python entry points `main.py` and `repo.py`, the repo-root `pyproject.toml` (version string), and an optional repo-root `.env`.

## Notes
- `ENGINE` comes from `CONTAINER_ENGINE` and defaults to `docker`. The comments mention podman-compose.
- Host mode never falls back the other way. If no usable host interpreter exists, a `--host` or auto-host run falls back to the container. A container-bound command never runs on the host unless forced.
- The header comments say the vault mirror, `.2brainignore` scope prompts and the `--no-map`, `--force-all`, `--plan`, `--update` and `--preset` flags are handled by `repo.py`. This script just passes them through.
- The Floorplan/Mermaid download cache is `${XDG_CACHE_HOME:-$HOME/.cache}/2brain/floorplan`. It is created before container runs so the engine doesn't create it root-owned.
- The repo-path substitution uses `${ARGS[@]/__REPO_PATH__/...}`. An argument that merely contains that literal placeholder text would also be rewritten.
- The script runs with `set -euo pipefail`, and every path ends in `exec`, so the Python or compose process's exit code is the script's exit code.
