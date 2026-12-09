---
source: tests/test_cli_commands.py
generated_at: 2026-12-09T00:15:32.827224+00:00
model: claude-code:claude-sonnet-5-5
---

# tests/test_cli_commands.py

## Purpose
Guards against drift in the CLI subcommand list. The list exists in four places: the argparse parser in `scripts/repo.py` (the source of truth), its `_HANDLERS` table, and the two shell wrappers `scripts/2brain.sh` and `scripts/2brain.ps1`. The wrappers run before Python is available, so they keep their own hard-coded lists. These tests fail when any of them diverges.

## Key elements
- `cli` (module-scoped fixture): loads `scripts/repo.py` by file path with `importlib.util`, under the module name `repo_cli_under_test`. A path load is needed because the file shares its name with the `repo/` package.
- `test_every_parser_command_has_a_handler`: the command set from `_build_parser()` must equal the keys of `_HANDLERS`.
- `test_shell_wrapper_lists_the_parser_commands`: regex-extracts the `COMMANDS="..."` line from `2brain.sh` and compares its space-separated names to the parser's commands.
- `test_powershell_wrapper_lists_the_parser_commands`: regex-extracts `$commands = @(...)` from `2brain.ps1`, collects the single-quoted names, and compares them to the parser's commands.
- `test_default_command_is_all` (parametrized): `_with_default_command(argv, commands)` inserts `all` when no subcommand is given. For example, `["."]` becomes `["all", "."]`, `[]` becomes `["all"]`, and `["--force-all"]` becomes `["all", "--force-all"]`. An explicit `wiki` is left alone, and `--help` passes through unchanged.
- `test_no_map_belongs_to_all`: `--no-map` parses to `no_map is True` for `all`.
- `test_no_map_is_rejected_on_another_command`: `graph . --no-map` raises `SystemExit`.

## Relationships
- The only graph neighbor is `tests/test_preflight.py`. This file doesn't import it or share code with it, so there is no direct interaction.
- Outside the graph, the tests exercise the private API of `scripts/repo.py` (`_build_parser()`, which returns `(parser, commands)`, plus `_HANDLERS` and `_with_default_command`). They also read `scripts/2brain.sh` and `scripts/2brain.ps1` as plain text.

## Notes
- The wrapper checks depend on the exact syntax of the `COMMANDS="..."` and `$commands = @('a', 'b')` lines. Reformatting those lines, for example spreading the PowerShell array over multiple lines with nested parentheses, can break the regexes. An unmatched pattern fails with an explicit assertion message.
- When you add a subcommand, update the parser, `_HANDLERS`, and both wrapper scripts.
