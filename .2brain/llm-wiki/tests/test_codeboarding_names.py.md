---
source: tests/test_codeboarding_names.py
source_sha256: a026ecc841f2167f4d709c6c591d6ff9ae4eee4848bcb18dabd995115c8774dc
context_sha256: e31185d5ea49dd816abfe7fa01a6dcacca83dd3741b9684d6193ec6a4dcfd559
generated_at: 2026-12-09T00:15:44.405624+00:00
model: claude-code:claude-sonnet-5-5
---

# tests/test_codeboarding_names.py

## Purpose
Unit tests for the unique-name patch in `patches/codeboarding/unique_names.py`. CodeBoarding uses component names as unique keys (page filenames, Mermaid ids, relation lookup), so an LLM repeating a name crashed `render_docs()`. These tests pin the patch's pure logic using lightweight stand-in objects instead of real CodeBoarding types.

## Key elements
- `_comp(component_id, name)`: builds a `SimpleNamespace` standing in for CodeBoarding's `Component`.
- `_analysis(components, relations=None)`: builds a `SimpleNamespace` standing in for `AnalysisInsights`, with `components` and `components_relations`.
- `_relation(src, dst)`: builds a relation whose `src_name`/`dst_name` mirror the components' current names.
- `TestEnforceUniqueNames`: tests `enforce_unique_names(root, subs)`, which renames in place and returns the number of renames. It covers these cases:
  - A child that reuses its parent's name becomes `"Name (5.2)"`, using the component id as the suffix.
  - Duplicate siblings keep the first and rename later ones, e.g. `"Runner (2)"`.
  - Collisions are detected by the sanitized, casefolded `name_key`. For example, `"Seed & Flow"` and `"seed flow"` collide, and the second is renamed.
  - The root page name `"Overview"` is reserved, so a component with that name becomes `"Overview (1)"`.
  - Shallower components win over deeper ones, even across different branches.
  - A second call is idempotent and returns 0.
  - A tree with unique names is left untouched and returns 0.
  - Relation `src_name`/`dst_name` values are updated in both the root's and the sub-analysis's `components_relations`.
- `TestCollidingNames`: tests `colliding_names(names, parent_name)`. The details-agent validator reports its result to the model. It flags names that reuse the parent's name or repeat a sibling's name, and returns `[]` for clean names.

## Relationships
- Imports `colliding_names`, `enforce_unique_names` and `name_key` from `unique_names`, the module at `patches/codeboarding/unique_names.py`. It is the only code under test.
- Uses `SimpleNamespace` to fake CodeBoarding's `Component`, `AnalysisInsights` and relation objects. CodeBoarding itself is not needed to run the tests.

## Notes
- The import is `from unique_names import ...`, not a package path. The patch directory must therefore be on `sys.path` when the tests run, and the file's contents don't show how that is arranged.
- The `subs` argument to `enforce_unique_names` is a dict from parent component id to that component's sub-analysis, e.g. `{"5": _analysis([child])}`.
