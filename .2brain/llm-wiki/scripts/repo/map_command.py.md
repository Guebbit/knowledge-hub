---
source: scripts/repo/map_command.py
generated_at: 2026-12-09T00:11:16.153184+00:00
model: claude-code:claude-sonnet-5-5
---

# scripts/repo/map_command.py

## Purpose
Implements `2brain map`: builds a visual, browsable map of a repository using a pinned Floorplan checkout. It is the last step of `all` (skipped with `--no-map`) and can also run alone. Output goes under `<repo>/.2brain/map/` (`config.MAP_DIR`), with `index.html` as the result. No server is started.

## Key elements
- `run_map(repo_path)`: the entry point; returns an exit code. The flow is:
  1. Load the graph and create the map dir with a `.gitignore` containing `*`.
  2. Run Floorplan's scan script and rename the repo in the scan to its host-side name.
  3. Collect the files Floorplan classed as code.
  4. Select documentable files and group them into modules.
  5. Write `architecture.json` and `descriptions/2brain.json`.
  6. Run Floorplan's build script with `--no-claude-md`.
  7. Install Mermaid, refresh the start page, and print the Floorplan SHA, code-file count, timing, the `ASSIGNMENT` line (if present), the host path and a `file://` URL.
- `_graph_or_error`: loads the typed graph. If it is missing or unreadable, it raises a `UserError` that says to run `2brain graph <repo>` first.
- `_code_files`: reads the scan JSON and returns the paths with category `code`.
- `_module_summaries`: maps each module directory to the purpose line of its module note, for modules that have a note.
- `_file_purposes`: maps each file path to the purpose line of its wiki page, for files that have a page.
- `_real_repo_name`, `_rename_scan_repo`: replace the in-container mount name with the host repo name in the scan, so Floorplan's panels show the real name.
- `_host_url`: builds the host-side path and `file://` URL of `index.html`.
- `_install_mermaid_or_warn`: copies Mermaid next to the map. On `OSError` or `UserError` it only prints a warning, and diagrams then need internet.
- `_write_json`: writes indented JSON and creates the parent folder.
- Constants: `_MAP_GITIGNORE`, `_SCAN_SUBPATH` (`.cache/scan.json`), `_DESCRIPTIONS_SUBPATH`, `_ASSIGNMENT_LINE`, `_HOST_REPO_ENV` (`REPO_HOST_PATH`).

## Relationships
- `scripts/repo/floorplan.py`: supplies `pinned_scripts`, `run_script` and `FLOORPLAN_SHA`, which fetch and verify the pinned Floorplan and run its scan and build scripts.
- `scripts/repo/graph_data.py`: supplies `Graph` and `load_model`, which read the typed graph from the path in `config.GRAPH_JSON`.
- `scripts/repo/vault.py`: supplies `repo_display_name`, used for module note names and the architecture title.
- `scripts/shared/utils.py`: supplies `UserError`, raised for user-facing failures.
- `scripts/repo.py` and `scripts/repo/commands.py` are graph neighbors. This file's docstring names the `map` command and `all`, which are the likely callers of `run_map`, but the call site is not visible here.
- `docs/graph-map.md` is a graph neighbor and presumably documents this feature, but the file does not show it.

## Notes
- The graph must exist first. Without it, `run_map` stops with a `UserError`.
- `REPO_HOST_PATH`, set by the wrapper, makes the printed path and URL, and the repo name in the scan, refer to the host rather than the container.
- Failures to read the candidate files (`FileNotFoundError`, `ValueError`) are re-raised as `UserError`.
- The map folder is self-ignored by git (`.gitignore` with `*`) and is regenerated on demand.
