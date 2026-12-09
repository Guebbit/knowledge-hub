---
source: scripts/repo/injection.py
source_sha256: ed33161b6c5a174c01a0eec98e7d49d40c8f3dac7e4be9adf048be39ee58d609
context_sha256: 2fb7aafe1cf3f18aaba46bd004675c3b5766f59291f2e1868f20ce2e962efb13
generated_at: 2026-12-09T00:10:17.821742+00:00
model: claude-code:claude-sonnet-5-5
---

# scripts/repo/injection.py

## Purpose
Writes small "bridge" instruction files for Claude, Copilot and Cursor. These files point assistants at the generated `<OUT_DIR>/REPO_CONTEXT.md`, so responses are grounded in the latest 2brain artifacts. The module also writes repo-hygiene files (`.gitattributes`, `.gitignore`, and `.graphifyignore`). `.graphifyignore` is written only when git's own ignore rules don't already cover the generated directories, so graphify doesn't re-ingest generated Markdown as source.

## Key elements
- `AI_TARGETS` — the canonical tuple `("claude", "copilot", "cursor", "neutral")`. `repo.py` imports it so the CLI choices and this module's validation share one definition.
- `_probe_artifacts(repo)` — returns `(path, description)` pairs for artifacts that exist and have real content. These are the graph report, the execution doc, the repo memory report (only if memory entries exist), the llm-wiki dir, the modules dir, and the arch dir. It deliberately never lists `repo-index.json`. It is the single source for both `_routing_rules` and `write_repo_context`'s listing, so the two can't drift.
- `_freshness_note(head)` — builds a per-file freshness rule that uses `git diff --quiet <head> -- <file>` instead of a HEAD comparison. It returns an empty string when there is no head.
- `_routing_rules(repo, *, head)` — builds the "Where to look" trigger list. A trigger is emitted only for artifacts that actually exist. It also includes the `2brain structure ... path/show` and `2brain query` fallbacks, plus the freshness note.
- `_report_section` and `_graph_report_highlights` — parse the graph report for its "God Nodes" and "Hyperedges" sections. They inline up to 10 god nodes as "Most-used code" and the hyperedge titles as "Cross-cutting flows". A missing report or section is silently omitted.
- `_claude_inline` — the managed CLAUDE.md block, which is only an `@`-import of the primary context file.
- `_copilot_inline` and `_cursor_rule` — these cannot import, so they inline the routing rules. The Cursor rule is an `alwaysApply` rule with `globs: ["**/*"]`.
- `_write_if_changed` — writes a file only when its content differs, and returns whether it wrote.
- `_replace_or_append` — replaces the managed marker block in a file, or appends or creates it. It is parameterised by marker and pattern.
- `_git_ignores` — checks whether git's exclude rules already cover a path, using `--no-index` so tracked status is ignored. The rest of the function lies beyond the visible content.
- Markers — `<!-- 2brain:start … -->` / `<!-- 2brain:end -->` for Markdown files. `# 2brain:start …` / `# 2brain:end` for line-oriented files (`.graphifyignore`, `.gitattributes`).

## Relationships
- `scripts/repo.py` imports `AI_TARGETS` from here. This file's comments also reference `repo.py`'s `_GRAPH_CLUSTER_MIN_NODES`.
- `scripts/repo/vault.py` — `repo_display_name` is used to build the module-index path in `_routing_rules`.
- `scripts/repo/options.py` isn't referenced in the visible content.
- The file also imports the memory, git, html_view and start_page modules and the shared config. The config supplies the output and directory names, and the memory loader decides whether the memory report is listed. The use of git, html_view and start_page is not visible in the shown portion of the file.

## Notes
- Each managed block is delimited by markers. Re-running replaces only that block, and any user content outside it is preserved.
- Marker detection checks only the start marker (`marker_start in content`). If a start marker is present but the end marker is missing, the regex won't match and nothing is replaced.
- `_claude_inline` deletes `repo` and `head` because it has no inline routing rules to build. This is deliberate: Claude Code resolves `@`-imports, so repeating the rules would duplicate text already in the primary context file.
- The artifact set is gated on content, not just existence. For example, an empty memory report or an empty wiki directory is never advertised.
