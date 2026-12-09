---
source: patches/codeboarding/apply.py
generated_at: 2026-12-09T00:03:33.005594+00:00
model: claude-code:claude-sonnet-5-5
---

# patches/codeboarding/apply.py

## Purpose
Build-time patcher for the vendored CodeBoarding package. `Dockerfile.scripts` runs it with CodeBoarding's own interpreter right after install. Each patch is an exact-text replacement that must match exactly once, so a CodeBoarding release that moves an anchor fails the build instead of silently shipping stock behaviour. Re-running on an already patched tree is a no-op. The anchors were verified against CodeBoarding 0.13.8 and 0.13.10.

## Key elements
- `_site_packages()` finds CodeBoarding's site-packages by importing `agents` and taking the parent of its package directory.
- `_patch(path, marker, replacements)` is the shared engine:
  - It skips the file if `marker` is already present.
  - It requires each `old` anchor to occur exactly once, otherwise `sys.exit("PATCH FAILED ...")`.
  - It checks that the marker is present after patching, writes the file, and runs `py_compile` on it.
- `patch_agent(site)` edits CodeBoarding's `agent.py` (under `agents/` in site-packages):
  - It adds `import os` if missing.
  - It reads the agent-invocation timeouts from `CODEBOARDING_AGENT_TIMEOUT_FIRST` (default 300) and `CODEBOARDING_AGENT_TIMEOUT_RETRY` (default 600).
  - It imports `ContextBudgetMiddleware` from `codeboarding_context_budget` and passes `middleware=[ContextBudgetMiddleware()]` to `create_agent()`.
- `patch_read_file(site)` edits CodeBoarding's `read_file.py` (under `agents/tools/`):
  - It adds `_CHUNK_LINES` and `_HALF_CHUNK`, driven by `CODEBOARDING_READ_FILE_LINES` (default 300, minimum 20).
  - It replaces the hardcoded 300/150 line-window arithmetic and updates the tool description text.
- `patch_unique_names_save(site)` edits CodeBoarding's `diagram_generator.py` (under `diagram_analysis/`). After `assert_scope_containment`, it calls `enforce_unique_names(root_analysis, sub_analyses)` and logs a warning if anything was renamed.
- `patch_name_validator(site)`:
  - In CodeBoarding's `validation.py` (under `agents/`) it adds a `parent_name` field to the validation context and a new `validate_distinct_child_names` validator.
  - That validator rejects children that reuse their parent's name or a sibling's.
  - In CodeBoarding's `details_agent.py` (under `agents/`) it imports the validator, passes `parent_name=component.name`, and appends the validator to the validation list.
- `install_unique_names(site)` copies the sibling `unique_names.py` into site-packages under the module name `codeboarding_unique_names`.
- Module constants: `MIDDLEWARE_SOURCE` and `MIDDLEWARE_MODULE` (`context_budget.py` → `codeboarding_context_budget`), and `UNIQUE_NAMES_SOURCE` and `UNIQUE_NAMES_MODULE` (`unique_names.py` → `codeboarding_unique_names`).

## Relationships
- It operates on files inside the installed CodeBoarding package, not on files in this repository. It also reads sibling sources `context_budget.py` and `unique_names.py` from its own directory via `HERE`.
- Per its docstring, the timeout and read-chunk env vars are set by another component that derives them from the model's context window. The injected middleware is a no-op unless `CODEBOARDING_CONTEXT_WINDOW` is set.

## Notes
- Idempotency is decided per file by a marker string. Changing a marker, or a patch that only partly applied, can skip or fail the patch.
- A changed anchor is a hard failure (`sys.exit`). Update the anchors in this file when upgrading CodeBoarding.
- The file's own docstring describes a patch 5 where the validator is the first line of defence and the save-time renaming (patch 4) is the fallback.
- The listing was truncated after `install_unique_names`. Any later code, such as the middleware install or a `main`, isn't covered here.
