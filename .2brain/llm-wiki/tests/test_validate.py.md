---
source: tests/test_validate.py
source_sha256: df05db239b45c285780a461889b0e7a118d4beda589d860568e7f47d771e0034
context_sha256: fc1b2bd806dc4e2c9f7f4c704fd0ff54cad32db3f3d5eede67f9d970e5620286
generated_at: 2026-12-09T00:21:32.216522+00:00
model: claude-code:claude-sonnet-5-5
---

# tests/test_validate.py

## Purpose
Tests for `repo.validate`, the checks that validate LLM-generated wiki pages, and for the correction loop in `llm_wiki` that uses them. The validator tests run on plain strings. The loop tests run `llm_wiki.generate` on a one-file temporary repo with a scripted fake LLM.

## Key elements
- **Fixtures and helpers**
  - `_page()` builds a valid wiki page (title, Purpose, Key elements, Relationships) with overridable sections.
  - `_notes()` appends a `## Notes` section to that page.
  - `_fixture_page()` builds a page that is valid for the one-file graph. It uses `_STANDALONE` as its relationships text because that graph has no neighbors.
  - `_CONTENT`, `_NEIGHBORS` and `_KNOWN` (a `KnownFiles.from_paths(...)` value) are shared inputs.
- **Validator test classes**
  - `TestStructure` covers `check_structure`: wrong title, preamble before the title, a whole-page code fence, a missing section, and an optional Notes section.
  - `TestSymbols` covers `check_symbols`. It checks that call syntax is reduced to the name, that unknown symbols get a "closest match" suggestion, that dotted names are checked, that prose in backticks is ignored, and that only Key elements is checked.
  - `TestRelationships` covers `check_relationships`: neighbor paths and basenames pass, and invented files are flagged with the closest neighbor as the suggestion.
  - `TestPaths` covers `check_paths`. It flags mangled directory prefixes and suggests the closest real path. It checks every section except Relationships. A bare filename passes if any repo file has that name. Dotted code names, URLs and globs are ignored.
  - `TestEmptySections` covers `check_empty_sections`. `TestValidatePage` covers `validate_page`, which skips the content checks when the structure is broken.
  - `TestFormatting` covers `format_problems` (it includes "Did you mean ...?") and `correction_prompt`.
- **Loop test infrastructure**
  - `ScriptedLlm` is a fake `call_llm` that returns replies in order, repeating the last one, and records the prompts.
  - `one_file_repo` is a fixture that writes `src/a.ts` and a minimal graph JSON.
  - `_page_calls` counts only prompts containing "wiki page for the file", which excludes overview calls.
  - `_run` monkeypatches `llm_wiki.call_llm` and calls `llm_wiki.generate`.
- **Loop test classes**
  - `TestCorrectionLoop` checks that:
    - a good page costs one call;
    - a bad symbol, an invented relationship or an empty section triggers exactly one correction call;
    - a second failure is kept with a "still has problems" warning, no third call, and the page is still written.
  - `TestCheckSummary` checks the per-check "flagged N of M pages" counts and output, and `PageCounts.render_checks()`. That method lists only flagged kinds, in check order.
  - `TestWeakModelWarning` checks that a small Ollama model (`qwen3:8b`) triggers a "small model" warning that mentions "14B+". The visible part of the file shows the start of the large-model test, which expects no warning.

## Relationships
- **`scripts/repo/validate.py`**: the module under test. The file imports `CheckKind`, `KnownFiles`, the `check_*` functions, `correction_prompt`, `format_problems` and `validate_page` from it.
- **`scripts/repo.py`**: the file imports `llm_wiki` through the `repo` package and drives `generate`, `PageCounts` and the `call_llm` seam.
- **`scripts/shared/providers.py`**: supplies `LlmTarget`, the provider/model pair passed to `generate` and returned by `ScriptedLlm`.

## Notes
- The tests import `repo` and `shared` as top-level packages, so `scripts/` must be on the import path.
- The loop tests replace `llm_wiki.call_llm` and never call a real model.
- Suggestions come from close-match lookup. A near-miss such as `parseConfg` gets a suggestion, and a name with nothing close gets `None`.
