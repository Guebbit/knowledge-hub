---
source: patches/codeboarding/unique_names.py
generated_at: 2026-12-09T00:04:03.346199+00:00
model: claude-code:claude-sonnet-5-5
---

# patches/codeboarding/unique_names.py

## Purpose
Guarantees that component names in CodeBoarding's analysis tree are unique. CodeBoarding uses display names as unique keys for rendered page filenames, Mermaid node ids and the id→name map behind relations. The LLM supplies those names and nothing makes them unique, so a child reusing its parent's name causes an "Output filename collision" in `render_docs()` and silently merges diagram nodes. This 2brain patch is installed into CodeBoarding's venv as `codeboarding_unique_names` by `patches/codeboarding/apply.py` and is called from `finalize_for_save`.

## Key elements
- `RESERVED_KEYS` — frozenset of keys taken before any component is seen (`{"overview"}`, the root page's filename stem).
- `name_key(name)` — collision key: runs of non-word characters become `_`, then casefold. This mirrors CodeBoarding's `sanitize()` plus the renderer's casefold.
- `colliding_names(names, parent_name)` — returns the names that match the parent's key or repeat an earlier sibling's. It is the first layer and backs a details-agent validator, so the model can pick a better name before anything is saved.
- `enforce_unique_names(root, sub_analyses)` — the second layer and the actual guarantee. It renames colliding components in place across the whole tree and returns how many it renamed. Calling it again changes nothing.
- `_walk_breadth_first` — yields components with ancestors before descendants and siblings in list order. It looks up each component's children in `sub_analyses` by `component_id`.
- `_rename_collisions` / `_free_name` — a component whose key is already taken is renamed to `"<name> (<component_id>)"`. If that is also taken, it becomes `"<name> (<component_id>-N)"` with N counting up from 2.
- `_sync_relation_names` — after renames, sets each relation's `src_name` / `dst_name` from its `src_id` / `dst_id` using the current names. Ids not in the map keep their existing names.

## Relationships
- `tests/test_codeboarding_names.py` tests this module on the host. This works because the module has no CodeBoarding imports.
- `patches_codeboarding_unique_names_py_any` appears in the neighbor list, but nothing in the file content shows an interaction with it.
- Outside the graph neighbors, the docstring says `patches/codeboarding/apply.py` installs the module into CodeBoarding's venv, and `finalize_for_save` calls `enforce_unique_names` just before the analysis is saved.

## Notes
- It uses duck typing only, on `.name`, `.component_id`, `.components` and `.components_relations`.
- The earliest component in breadth-first order keeps its name. Later collisions are the ones renamed.
- Renaming happens before save, so `analysis.json` itself is consistent.
- Relation names are re-synced only when at least one component was renamed.
- The root analysis and every entry in `sub_analyses` have their relations synced.
