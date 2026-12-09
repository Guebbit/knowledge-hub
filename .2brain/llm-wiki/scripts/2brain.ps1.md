---
source: scripts/2brain.ps1
generated_at: 2026-12-09T00:04:45.941401+00:00
model: claude-code:claude-sonnet-5-5
---

# scripts/2brain.ps1

## Purpose
Windows/PowerShell wrapper for the `2brain` tool (CPU/cloud, no GPU). It mirrors the shell version and targets the Windows compose file. It offers two modes: quick Obsidian note creation, and repository intelligence (graph, wiki, arch, map, query, and so on). Both run inside the `scripts` compose container. Behavior is preset-driven through `.env` (`PRESET_*` / `REPO_PRESET_*`), and `--preset NAME` overrides it.

## Key elements
- **`ConvertFrom-DotEnv`**: parses `KEY=VALUE` lines into an ordered hashtable. It skips blanks and comments, accepts an `export ` prefix, strips one pair of matching quotes, and drops ` #` inline comments from unquoted values.
- **`Set-MissingEnvironment`**: sets process env vars from the parsed pairs only if they are unset or empty, and returns the names it set. The caller's environment therefore wins over `.env`.
- **`$forwardEnv`**: builds `-e NAME` flags for every env var whose name matches `^(PRESET_|REPO_|DEFAULT_PRESET$)`, except `REPO_HOST_PATH`. This lets shell overrides reach the container, because compose `env_file` only reads the `.env` file.
- **`$ttyFlags`**: adds `-T` when stdin is redirected (pipe or CI) so compose doesn't allocate a pty.
- **`--version` / `-v`**: reads the `version = "..."` line from `pyproject.toml` and prints `knowledge-hub <version>`.
- **Note mode (`-q` / `--quick`, first argument only)**:
  - It rewrites `--from-file` host paths to container paths: `/vault/...` for files under `vault/`, `/scripts/...` for files under `scripts/`, and otherwise a read-only `/input` bind-mount of the file's directory.
  - It then runs `python -u /scripts/main.py` in the container.
- **Repo mode (default)**:
  - `$commands` lists the known subcommands: `all`, `graph`, `check`, `hook`, `reindex`, `query`, `structure`, `remember`, `wiki`, `arch`, `map`.
  - A leading subcommand name is passed through as is. The first argument that is a real directory becomes the target repo and is replaced with `/target-repo`. With no directory argument, the current directory is used.
  - It mounts the repo at `/target-repo:rw` and a cache dir at `/floorplan:rw`, sets `REPO_HOST_PATH`, and runs `python -u /scripts/repo.py` in the container.

## Relationships
No graph neighbors, so it has no tracked dependencies on other files. It only invokes `docker compose` and passes paths and commands into the container.

## Notes
- If no subcommand is given, the usage header says a bare `2brain <repo>` is shorthand for `all`. The wrapper itself does not add `all`.
- `-q` is only recognised as the first argument, so a note topic or query that contains `-q` is not misread as a mode switch.
- `--no-deps` stops the `ollama` service from starting automatically. Local ollama presets need `docker compose -f docker-compose.windows.yml up -d ollama` run first.
- The cache for pinned third-party downloads (Floorplan, Mermaid) is `%LOCALAPPDATA%\2brain\floorplan`. It is created on every repo-mode run.
- The `--from-file` path check uses `StartsWith` against `vault` and `scripts` under the repo root. This match is case-insensitive.
- Per the header comments, the Docker image must be built once first with `docker compose -f docker-compose.windows.yml build scripts`.
- Per the header comments, wiki and arch output is mirrored into `vault/Projects/<repo>/Generated/` when a vault is found. `REPO_MIRROR_VAULT=0` or `--no-mirror-vault` disables this. The mirroring is not done in this script.
