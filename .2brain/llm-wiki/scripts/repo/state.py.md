---
source: scripts/repo/state.py
source_sha256: 2842f1b0c09921562cfee8d04ff0128c5e0ac99b48bda5dacbd8840a86904089
context_sha256: fed5fa80bdaa1dacb40587f7538cd9717678889d95851c2a765db3d2b257c655
generated_at: 2026-12-09T00:13:11.297947+00:00
model: claude-code:claude-sonnet-5-5
---

# scripts/repo/state.py

## Purpose
Owns the run-state file (`<repo>/.2brain/.2brain-state.json`) and the git baseline it pins. The file records which commit the graph was built at, so `2brain check` and the post-commit hook can measure how far the repo has drifted. All reading, writing, and "what changed since then" logic lives here.

## Key elements
- `STATE_FILE_SUBPATH`: state file path relative to the repo root, built from `config.OUT_DIR` and `config.STATE_FILE`.
- `STALE_EXCLUDES`: git `:(exclude)` pathspecs built from `GENERATED_DIR_PREFIXES` and `GENERATED_FILES`, so 2brain's own output doesn't count as drift.
- `state_file(repo_path)`: resolves the state file path for a repo.
- `resolve_threshold()`: reads `REPO_STALE_THRESHOLD` (default 5). The value is clamped to at least 0, and a non-integer falls back to 5.
- `write_state(repo_path, *, pipeline, head=None)`: writes JSON with `generated_at`, `head`, `threshold` and `layers`. It skips with a message if the path isn't a git repo or HEAD can't be resolved. If `head` is omitted, it uses the current HEAD.
- `load_state` / `read_state`: `load_state` returns the parsed dict, or `None` if the file is missing, unparseable, or not an object, and prints nothing. `read_state` prints a hint when the file is missing and raises `UserError` when it is corrupt.
- `refresh_state_layers(...)`: updates the layer results while keeping the given `head`. It does nothing if `head` is empty.
- `baseline_head(repo_path)`: returns the recorded `head` quietly, or an empty string if there is none.
- `arch_rate(repo_path)`: returns the last arch run's `seconds_per_file` if it is a positive number, otherwise `None`.
- `is_generated_path(path)`: true for paths 2brain generates.
- `parse_porcelain_z(stdout)`: parses `git status --porcelain -z` output into a set of paths. For rename/copy entries it keeps the new path and skips the following old-path field.
- `changed_files_since(repo_path, base_commit)`: the union of `git diff --name-only base..HEAD` and `git status --porcelain` (including untracked files), minus generated paths.
- `check(repo_path)`: prints the staleness verdict and a preview of up to 10 changed paths. It returns exit code 0 (fresh), 1 (no baseline) or 2 (stale). Stale means the threshold is above 0 and the changed count is at or above it.

## Relationships
- Imports `GENERATED_DIR_PREFIXES`, `GENERATED_FILES`, `OUT_DIR` and `STATE_FILE` from `scripts/shared/config.py`.
- Imports `UserError` and `now_iso` from `scripts/shared/utils.py`.
- Performs all git access through a `git` helper module (`in_repo`, `resolve_head`, `output`, `capture`), which is imported from the `repo` package. That module is not among the listed graph neighbors.
- The module docstring names `2brain check` and the post-commit hook as consumers of this state. Those flows live in neighbors such as `scripts/repo/commands.py`, `scripts/repo/hook.py`, `scripts/repo/layers.py` and `scripts/repo.py`. The source shown doesn't include their call sites, so I can't tell which of them call which function here.

## Notes
- **The baseline moves only with the graph.** `head` must advance only when graphify runs. The wiki and arch layers rebuild the index without touching the graph, so they should pass the prior head (see `baseline_head` and `refresh_state_layers`). Otherwise `--check` would report a stale graph as fresh.
- `check` raises `UserError` when the path isn't a git repo, when the state has no `head`, or when the baseline commit no longer exists.
- Exit code 1 from `check` (no baseline) is distinct from a `UserError`. A corrupt state file raises through `read_state`.
