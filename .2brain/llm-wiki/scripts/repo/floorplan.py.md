---
source: scripts/repo/floorplan.py
source_sha256: 859275a5cdb195985c6c13ac7964729a3dd9c084f2c5a7da7b263e125fd08736
context_sha256: df4cfb0629951dd3d94b203674aa5d3178e6dc33aa85540498176a55a1f579e1
generated_at: 2026-12-09T00:07:47.397823+00:00
model: claude-code:claude-sonnet-5-5
---

# scripts/repo/floorplan.py

## Purpose
Fetches and runs Floorplan, a third-party Node tool, for the repo map feature. The code is pinned to one full 40-char commit SHA and is never vendored. It is fetched at run time into a per-user cache directory. A checkout that doesn't match the pin is rejected before `node` runs. The scripts it runs are `scan.mjs` and `build.mjs`, and neither needs AI.

## Key elements
- `FLOORPLAN_URL` is the upstream GitHub repo, fetched over HTTPS.
- `FLOORPLAN_SHA` is the audited release (0.6.3), as a full SHA. Bump it only together with a fresh audit in `docs/graph-map.md`.
- `_SCRIPTS_SUBPATH` is `skills/floorplan/scripts`, where the scripts sit inside the checkout.
- `_NODE_TIMEOUT` is 600 seconds per node step.
- `_git_step(checkout, args, *, action)` runs one git command through the `git` helper. On a non-zero exit it raises `UserError("could not <action>: ...")`.
- `_checkout_is_pinned(checkout)` is true only if `.git` exists, `HEAD` equals the pin, and `git status --porcelain` is empty.
- `_fetch_pinned(checkout)` deletes and recreates the directory, then runs `init`, a shallow `fetch --depth 1` of the SHA, and a detached `checkout FETCH_HEAD`. It then re-verifies `HEAD`. On a mismatch it removes the checkout and raises `UserError`.
- `checkout_dir(cache_root)` returns `cache_root / <SHA>`, one folder per SHA.
- `pinned_scripts(cache_root)` returns the verified scripts directory. It prints a "fetching" message and re-fetches if the checkout isn't pinned and clean.
- `run_script(scripts, name, *, repo, args)` runs `node <scripts>/<name> <repo> *args` with `cwd=repo`. It captures output and applies the timeout, then returns stdout.

## Relationships
- `scripts/repo.py` supplies the `git` helper that this file imports (`from repo import git`) and uses for every git call.
- `scripts/shared/utils.py` supplies `UserError`, which every failure path raises.
- `scripts/repo/map_command.py` is a graph neighbor. This file shows no direct import between them. Judging by `run_script`'s error text (`2brain map`) and `pinned_scripts`'s "Map" status line, it is the map command that uses this module.

## Notes
- `_fetch_pinned` verifies the checkout and `run_script` raises `UserError` on failure. A tampered or stale cache is deleted and re-fetched rather than run.
- `run_script` raises `UserError` in three cases:
  - `node` is missing. The message says to run `2brain map` through the container.
  - The run times out.
  - The exit code is non-zero. The message includes stderr, or stdout if stderr is empty.
