---
source: scripts/repo/execution.py
generated_at: 2026-12-09T00:07:34.754939+00:00
model: claude-code:claude-sonnet-5-5
---

# scripts/repo/execution.py

## Purpose
Extractor for the 2brain tool that gathers practical "how do I run/build/test this repo" metadata. It writes the result as a markdown summary to `<repo>/<config.OUT_DIR>/` under the filename `EXECUTION.md`. Sources are package scripts, Makefile targets, pyproject scripts, CI workflow commands, migration locations and tool hints, compose files, and `.env-example`.

## Key elements
- `generate(repo_path)`: entry point. It reads the facts, renders markdown, creates the output directory, writes the report file, and prints `Execution: <path>`.
- `ExecutionFacts`: frozen dataclass holding everything the report covers. Its fields are `package_scripts`, `make_targets`, `pyproject_scripts`, `workflows`, `migration_paths`, `migration_hints`, `compose_files`, `required_env` and `env_var_count`.
- `_read_facts(repo)`: calls each reader and assembles an `ExecutionFacts`. `_render_markdown` turns that into the page.
- `_read_package_scripts`: reads the `scripts` map from `package.json`. It returns `{}` on a missing file, bad JSON, or a non-dict value.
- `_read_make_targets`: parses Makefile targets. It skips recipe lines, comments, dot-prefixed targets, `%` pattern rules, and duplicates.
- `_read_pyproject_scripts`: merges `[project.scripts]`, `[tool.poetry.scripts]` (via `_poetry_scripts`) and `[tool.poe.tasks]` (via `_poe_scripts`, keyed `poe:<name>`). `_normalize_poe_task` flattens string, list or dict task definitions into one shell command, joining list and sequence entries with ` && `.
- `_read_workflows` and `_scan_workflow`: line-based scan of `.github/workflows/*.yml` and `*.yaml`. It collects the workflow `name:` and the distinct `run:` commands, capped at 12 per workflow. `_read_block_scalar` handles `|` and `>` block scalars.
- `_tracked_directories` and `_walked_directories`: list the repo's directories, using `git ls-files` first and falling back to an `os.walk` for non-git targets.
- `_is_migration_dir` and `_read_migrations`: find migration directories and hint files such as `alembic.ini` and `prisma/schema.prisma`. Suffix matches come from `_MIGRATION_DIR_SUFFIXES`.
- `_matches_script_keyword`: tokenizes a script name and checks it against `_SCRIPT_KEYWORDS` (test, build, lint, start, dev, check, format).
- Module constants: caps (`_MAX_WORKFLOW_RUN_COMMANDS`, `_MAX_MIGRATION_PATHS`, `_MAX_QUICK_COMMANDS`), `_CANONICAL_QUICK_COMMANDS`, compose globs, and regexes for Makefile, workflow, compose and env parsing.

## Relationships
- `scripts/repo.py` is the related top-level module for the `repo` namespace. This file imports `git` from that `repo` namespace.
- `scripts/repo/layers.py` is a sibling in the same package. This file's visible content shows no direct use of it.
- The `match` and `path` neighbors are not separate files. They correspond to the regex `match` objects and `Path`/`PurePosixPath` usage inside this module.

## Notes
- The workflow and Makefile parsers are line-based regex scans, not real YAML or Make parsers. Complex or unusual syntax may be missed.
- `_CANONICAL_QUICK_COMMANDS` sets priority for `_quick_commands`. Exact canonical names such as `test` and `build` are picked first, so many `lint:*` or `check:*` variants can't push them past the cap.
- Migration discovery uses git-tracked paths only, so ignored directories such as `node_modules` are skipped.
- Malformed `package.json` or `pyproject.toml` is silently treated as empty.
