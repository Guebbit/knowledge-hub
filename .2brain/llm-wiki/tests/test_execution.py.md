---
source: tests/test_execution.py
source_sha256: fb3d932054fde255a683a339cc8b318ea87a8e41fe24ec855beb0fd51c39b32e
context_sha256: a4090773c177cac454494df13c42eea0180cfa89953bc36967cce4d5b7e645d9
generated_at: 2026-12-09T00:16:09.399075+00:00
model: claude-code:claude-sonnet-5-5
---

# tests/test_execution.py

## Purpose
Tests for the container-runtime and quick-command extraction performed by the `execution` module. It covers parsing of compose files, required-env extraction from `.env-example`, compose file discovery, migration discovery, and the content of the generated execution document written by `generate()`.

## Key elements
- `_git_repo(path, files)`: helper that runs a real `git init`, sets a user name and email, writes the files, and runs `git add -A`. A `.gitignore` among the files therefore takes effect.
- `_COMPOSE`, `_COMPOSE_4_SPACE`, `_ENV_EXAMPLE`, `_PACKAGE_JSON_MANY_LINT_SCRIPTS`: fixtures for 2-space and 4-space compose YAML, an env example with `REQUIRED` and `PRESETS` sections, and a `package.json` with 25 `lint:*` scripts plus `test`.
- `TestReadComposeServices`: `_read_compose_services` returns each service's `name`, `image`, `volumes`, `depends_on` and a `build` flag. Parsing stops at a top-level sibling key such as `volumes:`.
- `TestReadComposeServicesIndentAgnostic`: 4-space indentation parses the same as 2-space.
- `TestReadComposeFiles`: `_read_compose_files` reads only known compose files that exist, and returns `[]` if none do.
- `TestDiscoverComposeFiles`: `_discover_compose_files` puts the base `docker-compose.yml` first, then variants alphabetically. It also finds `compose.yaml`.
- `TestReadRequiredEnv`: `_read_required_env` returns `(var, value)` pairs from the REQUIRED section only, and `[]` if the file is missing.
- `TestGenerateIncludesContainerRuntime`: `generate()` writes `## Container Runtime` and `## Required Environment` sections. It also checks that no knowledge-hub text leaks into a target repo's output (`pip install`, `cli wrapper`, `platform variant`, `container_engine`).
- `TestQuickCommandsPriority`: the `test` script survives the cap on quick commands and sorts first. `_quick_commands` checks canonical names across npm scripts, make targets and pyproject scripts, and returns `["npm run test", "make build", "dev"]` as its first three.
- `TestReadMigrations`: `_read_migrations` returns `(paths, hints)`. In a git repo it reports only tracked migration directories. Outside git it falls back to a walk that prunes `node_modules`.
- `TestReadEnvVarCount`: with no REQUIRED header, the output has a pointer line (`` `.env-example` defines 3 variables — copy it to `.env`. ``). With no env file, there is no `## Required Environment` section.

## Relationships
- Imports `execution` via `from repo import execution`, which relates these tests to `scripts/repo.py`. `execution` is the module under test.
- It calls the private helpers `_read_compose_services`, `_read_compose_files`, `_read_required_env`, `_quick_commands`, `_discover_compose_files` and `_read_migrations`, and the public `generate(path)`.

## Notes
- Most tests use `tmp_path` with plain files. Only the migration test with git tracking uses a real git repo.
- The tests assert on private helpers directly, so renaming them breaks the tests.
- Running these tests requires `git` on the PATH.
