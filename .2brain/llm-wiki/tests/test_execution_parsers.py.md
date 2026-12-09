---
source: tests/test_execution_parsers.py
source_sha256: f738632662252a7cfe5fef1ffdfc50935b49426c76ee30bc262098ca7c6632f2
context_sha256: 8e88263bdf4d7bf656fda94ba859d81288d068f59a6fa70d6515e01db5c38c1d
generated_at: 2026-12-09T00:16:24.501682+00:00
model: claude-code:claude-sonnet-5-5
---

# tests/test_execution_parsers.py

## Purpose
Characterization tests for the hand-rolled, line-based YAML/TOML readers in `execution.py` and for its Markdown renderer. PyYAML is deliberately not used in the host-side script, so these tests pin what the readers do with YAML shapes real repos use. They also pin the shapes the readers intentionally do not understand.

## Key elements
- `_WORKFLOW`: sample GitHub Actions workflow with inline `run:`, `|` block, `>-` folded block, and a duplicate command.
- `_write(path, text)`: helper that creates parent dirs and writes a UTF-8 file.
- `TestReadWorkflows` covers `execution._read_workflows`:
  - A missing directory returns `[]`.
  - It extracts `name`, a repo-relative `file`, and de-duplicated `run_commands`. Block scalars are kept as multi-line strings.
  - Quoted names are unquoted.
  - Run commands are capped at `_MAX_WORKFLOW_RUN_COMMANDS`.
  - Files are listed in sorted order, so a `.yaml` file named `a` comes before a `.yml` file named `b`.
  - Unsupported shapes yield no commands: `- run:` with a list dash, flow-style `{ run: x }`, and anchor aliases. The anchor's own `run:` line is still read.
- `TestReadComposeServicesShapes` covers `_read_compose_services`:
  - It handles 4-space indentation.
  - Flow-style lists (`[db]`) are ignored.
  - Parsing stops at the next top-level key.
  - Comments and blank lines are skipped.
  - Multiline scalars don't leak into lists.
  - An unknown key such as `ports` resets the list being collected.
- `TestReadPyprojectScripts` covers `_read_pyproject_scripts`:
  - It merges `[project.scripts]`, `[tool.poetry.scripts]` and `[tool.poe.tasks]`.
  - Poe entries get a `poe:` prefix. Sequences are joined with ` && `. Table-form poetry entries become `callable:...`.
  - A missing or invalid file returns `{}`.
- `TestQuickCommands` covers `_quick_commands`:
  - Canonical script names (e.g. `test` → `npm run test`) take priority over keyword matches under `_MAX_QUICK_COMMANDS`.
  - Poe tasks render as `poe <task>`.
- `_render(**overrides)`: builds an `execution.ExecutionFacts` from empty defaults and calls `_render_markdown`.
- `TestRenderMarkdown` covers:
  - Fallback lines for an empty repo.
  - The compose section.
  - Required env vars taking precedence over the variable-count fallback.
  - Script sections, workflow `run:` lines (newlines shown as ` ⏎ `), and migration sections.

## Relationships
- Imports `execution` from the `repo` package (`from repo import execution`). It tests that module's private helpers (`_read_workflows`, `_read_compose_services`, `_read_pyproject_scripts`, `_quick_commands`, `_render_markdown`), its constants, and the `ExecutionFacts` class.
- `scripts/repo.py` is a graph neighbor, but this file doesn't reference it directly. The import path suggests the `repo` package lives under `scripts/`.

## Notes
- Many tests assert limitations on purpose, such as flow-style lists, `- run:`, and anchors. Changing them means changing documented behavior, not fixing a bug.
- Tests use `tmp_path` and write real files. No mocks are used.
