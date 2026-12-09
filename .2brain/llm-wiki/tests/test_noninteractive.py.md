---
source: tests/test_noninteractive.py
source_sha256: b288dbb537882cd7b4c133e79c7d5ee7230e25c54122a98e2deeed553dc73277
context_sha256: a4090773c177cac454494df13c42eea0180cfa89953bc36967cce4d5b7e645d9
generated_at: 2026-12-09T00:19:49.474631+00:00
model: claude-code:claude-sonnet-5-5
---

# tests/test_noninteractive.py

## Purpose
Tests that the `REPO_NONINTERACTIVE` environment variable makes every interactive prompt behave as if there were no terminal. It also checks that the `reindex` and `remember` flows don't advance the graph baseline when graphify doesn't run.

## Key elements
- **`real_terminal` fixture**: patches `sys.stdin.isatty` to return `True` and removes `cli.NONINTERACTIVE_ENV` from the environment. This simulates a real TTY.
- **`TestDecideCanPrompt`**: a parametrized table test of `cli.decide_can_prompt(env, tty)`.
  - Values `"1"`, `"TRUE"` and `" yes "` disable prompting, so case and surrounding whitespace don't matter.
  - `"0"`, an empty string, or an unset variable leave the result decided by the TTY.
  - With no TTY, the result is always `False`.
- **`TestEveryPromptSiteHonoursTheSwitch`**: an autouse fixture makes `builtins.input` fail the test if it is called. With `REPO_NONINTERACTIVE=1`:
  - `options.resolve_ai_target(None)` returns `"neutral"`.
  - `scope.resolve(tmp_path)` returns an empty scope (`is_empty`, so everything is documented) and writes no scope file (`scope.scope_file`).
- **`TestEofOnTheAiTargetPrompt`**: if `input()` raises `EOFError`, `options.resolve_ai_target(None)` falls back to `"neutral"` instead of crashing.
- **`TestBaselineStaysPinnedWithoutGraphify`**: its `recorded` fixture stubs out the `layers` helpers and the state-writing function, and records the `head` passed to it.
  - `layers.run_reindex` and `layers.run_remember` must write the pinned head (`baseline_head` → `"pinned123"`).
  - They must not write the moved head (`git.resolve_head` → `"moved456"`).

## Relationships
- `scripts/repo.py` is the only graph neighbor. This test file imports `layers`, `options` and `scope` from the `repo` package that it fronts.
- The baseline tests monkeypatch `layers` internals (`require_pipeline_artifacts`, `execution_generate`, `build_layers`) so no real pipeline or git work runs.

## Notes
- The `input()` guard is installed through the `_no_input` autouse fixture, which applies only to `TestEveryPromptSiteHonoursTheSwitch`. `TestEofOnTheAiTargetPrompt` overrides `input` itself.
- `REPO_AI_TARGET`, `REPO_INCLUDE` and `REPO_EXCLUDE` are cleared in the tests so the environment can't short-circuit the prompt paths.
- The baseline test classes call `layers.LlmTarget("t", "m")` and pass `ai_target="neutral"`.
