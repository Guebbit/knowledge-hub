---
source: scripts/repo/scope.py
source_sha256: a6ecd76b6d943a2f1a566808fab1e7199200bbb6d0c2c5243266039b1dac6592
context_sha256: 37f8179131f5c243e35fa5741b6a273850c3ae0e62b7afd38b26d14ef241283d
generated_at: 2026-12-09T00:12:40.332163+00:00
model: claude-code:claude-sonnet-5-5
---

# scripts/repo/scope.py

## Purpose
Defines the path scope for 2brain: which files in a target repo the pipeline may document. The scope lives in a hand-editable `.2brainignore` at the target repo root, so it can be inspected and version-controlled with the code. It filters only *documentation* (which files get a wiki page, and so what reaches the vault and Obsidian graph). It deliberately does not filter graphify extraction, so the dependency graph stays complete.

## Key elements
- `Scope` — frozen dataclass holding `include` and `exclude` pattern tuples.
  - `is_empty` — true when both lists are empty.
  - `matches(rel_path)` — applies include first (if set, the path must match), then exclude (a match rejects it), otherwise allows. Exclude therefore always wins.
  - `describe()` — human-readable summary for log output.
- `SCOPE_FILENAME` — taken from `config.SCOPE_FILE`.
- `scope_file(repo_path)` — path to the repo's scope file.
- `load(repo_path)` — parses `.2brainignore` into a `Scope`. A missing or unreadable file gives an empty `Scope`. It reads `[include]` and `[exclude]` sections, case-insensitive, and drops comments and blanks.
- `save(repo_path, scope)` — writes the file with an explanatory header and both sections.
- `resolve(repo_path, *, cli_include, cli_exclude, rescope, interactive)` — the main entry point. It resolves the active scope and persists it where applicable (see Notes).
- `_spec` / `_pattern_factory` — compile and memoize `pathspec.PathSpec` matchers, in `_SPEC_CACHE`. They pick `gitignore` or the older `gitwildmatch` depending on the installed pathspec version.
- `_split_patterns` / `_prompt_patterns` — parse comma- or whitespace-separated pattern input, and prompt for it interactively.

## Relationships
- `scripts/shared/cli.py` — `resolve()` calls `can_prompt()` to decide whether an interactive prompt is allowed. The `_prompt_patterns` docstring says `REPO_NONINTERACTIVE=1` skips the prompt (see `scripts/shared/cli.py`).
- `scripts/repo/commands.py` and `scripts/repo/llm_wiki.py` are listed as graph neighbors. This file doesn't reference them, and its text doesn't show how they use it. Presumably they call `resolve` or `load`, but that is not visible here.
- `scripts_repo_scope_py_path` is listed as a neighbor, but nothing in the file content says what it is.
- The header text refers to a `2brain <repo> --rescope` flag, which maps to the `rescope` parameter.

## Notes
- `resolve()` precedence is: `--include`/`--exclude` args, then `REPO_INCLUDE`/`REPO_EXCLUDE` env vars, then the existing `.2brainignore`, then an interactive prompt (first run or `--rescope`), then everything.
- CLI args are merged onto the saved scope. Passing only one side keeps the other, and an empty string clears a side. The merged scope is saved to disk.
- Env var scopes are returned without being saved.
- On a non-interactive first run with no file, `resolve()` returns an empty `Scope` and writes no file, so a later interactive run still prompts. If a file exists and `--rescope` is set without a prompt available, the existing file is loaded.
- `_prompt_patterns` treats `EOFError` or `KeyboardInterrupt` as "no patterns". This stops a pty with nothing attached from hanging the run.
- `pathspec` is imported in a try/except. If it is missing, `_spec` raises `RuntimeError` on the first pattern match.
- `save()` rewrites the whole file, so any hand-written comments outside the standard header are lost.
