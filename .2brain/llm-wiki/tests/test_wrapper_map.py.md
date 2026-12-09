---
source: tests/test_wrapper_map.py
generated_at: 2026-12-09T00:21:45.701600+00:00
model: claude-code:claude-sonnet-5-5
---

# tests/test_wrapper_map.py

## Purpose
Tests that the 2brain wrappers run every command (including the map) in the single "scripts" container. `2brain.sh` is run for real in a sandbox against a fake container engine that logs each call. `2brain.ps1` can't run in the test environment, so its text is checked for the same rules.

## Key elements
- `Run` (frozen dataclass): the result of one wrapper invocation. It holds the exit code, the engine calls (as argv lists), the repo path, the cache path, and the `PRESET_X` value seen per call. The `only_call` property asserts there was exactly one call and returns it. The `mounts` property returns the `-v` values of that call.
- `wrapper` fixture: copies `2brain.sh` into a tmp dir with a stub `docker-compose.yml`, a fake engine script and a repo folder named `my-real-repo`. It returns a `run(*args, extra_env=...)` callable that sets `CONTAINER_ENGINE`, `FAKE_LOG`, `XDG_CACHE_HOME` and `HOME`, and removes `REPO_MODE`. The callable also exposes `run.root`.
- `_FAKE_ENGINE`: a bash script that appends its argv, and the value of `PRESET_X` in its environment, to log files, then exits 0.
- `TestOneContainer`: `all`, `map` and `graph` each make one scripts-container call ending in `repo.py <command> /target-repo` (the in-container path `/scripts/repo.py`). `--no-map` is passed through to `repo.py`.
- `TestNoTerminal`: with no TTY on stdin, the compose run gets `-T` before `scripts`. This is checked for both `all` and `-q`.
- `TestEnvPrecedence`: `.env` only fills unset variables. A caller's value wins, and an empty caller value still wins. Quotes and comments in `.env` are parsed correctly.
- `TestMounts`:
  - The repo is mounted at `/target-repo:rw`.
  - The cache dir is created and mounted at `/floorplan:rw`.
  - `REPO_HOST_PATH` is passed.
  - No `/work/<repo name>` path is built.
- `TestPowerShellWrapper`: text assertions on the PowerShell wrapper. These cover the two mounts, `REPO_HOST_PATH`, the `[Console]::IsInputRedirected` check with exactly two `@ttyFlags` uses, and no `map-fetch` or `map-run` containers.

## Relationships
- The graph neighbor `tests_test_wrapper_map_py_path` is the only listed neighbor. No interaction with it is visible in the file.
- Outside the graph, the tests locate the `scripts` folder relative to the repo root. They copy and execute `2brain.sh` from it, and read `2brain.ps1` as text.

## Notes
- The whole module is skipped if `bash` isn't on `PATH`.
- The cache path asserted is `$XDG_CACHE_HOME/2brain/floorplan`.
- The PowerShell tests are string-presence checks, so they catch drift from the shell script but don't prove the script works.
