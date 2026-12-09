---
source: scripts/repo/validate.py
source_sha256: d60934a63ae1717fc15e67d12078859f18c55d22cf04f973ecb8290a67af4fb5
context_sha256: f8619fe2e495a872fac333f760f7f793c90cc7f806ce207e3370337f727ea5cd
generated_at: 2026-12-09T00:13:27.053691+00:00
model: claude-code:claude-sonnet-5-5
---

# scripts/repo/validate.py

## Purpose
Validates a generated wiki page against facts the wiki already holds (page text, source file content, graph neighbors, repo file list). Small local models drift from the page template and invent symbols, so each error is named with the closest real answer. The model can then fix only those errors in one more round instead of the page being regenerated blind. All checks are pure.

## Key elements
- `CheckKind`: enum of check kinds (`STRUCTURE`, `SYMBOL`, `RELATIONSHIP`, `PATH`, `EMPTY_SECTION`). Callers decide which kinds are enforced.
- `Problem`: frozen dataclass with `kind`, `where`, `message` and an optional `suggestion`.
- `KnownFiles`: frozen index of repo paths, basenames and extensions. Built with `KnownFiles.from_paths`.
- `check_structure`: requires the title `# <rel_path>`, the sections Purpose, Key elements and Relationships, and no whole-page code fence.
- `check_symbols`: every backticked symbol in `## Key elements` must appear as an identifier in the file content. Dotted names are checked part by part.
- `check_relationships`: every path named in `## Relationships` must be a graph neighbor, the file itself, or the basename of one.
- `check_paths`: repo-looking paths in all other sections must be real repo files. URLs, globs and unknown extensions are ignored.
- `check_empty_sections`: flags required sections whose stripped body is under 12 characters.
- `validate_page`: runs all checks and returns a list of `Problem`.
- `format_problems`: renders one line per problem, `- [where] message`, with a "Did you mean" hint when a suggestion exists.
- `correction_prompt`: builds the follow-up prompt from the original prompt, the model's answer and the problems.

## Relationships
- `scripts/repo/llm_wiki.py` is the wiki generator. It is the likely caller of `validate_page` and `correction_prompt`, and it supplies the neighbors and file list.
- `tests/test_validate.py` is the test file for these checks.
- `scripts_repo_validate_py_enum` is a graph node listed as a neighbor. It is probably the extracted `CheckKind` enum, but nothing in this file shows its role.

## Notes
- If `check_structure` finds anything, `validate_page` returns only those problems and skips the content checks.
- `check_paths` skips `## Relationships`, which is held to the stricter neighbor list by `check_relationships`. This avoids reporting one slip twice.
- `KnownFiles` is built from the dependency graph, so a real file the graph never saw (gitignored or generated files, for example) can be wrongly flagged. The cost is one extra correction call.
- In `check_paths`, a path with a directory part must match exactly. A bare filename passes if any repo file has that name.
- Suggestions come from `difflib` with a 0.6 cutoff. For dead paths, a real file with the same basename is preferred whatever its directory.
