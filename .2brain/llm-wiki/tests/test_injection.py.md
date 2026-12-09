---
source: tests/test_injection.py
source_sha256: cdc76cd5784c2e020498dab5ee37019591bf9b8055f5ecaf2ce171d808efbf04
context_sha256: a4090773c177cac454494df13c42eea0180cfa89953bc36967cce4d5b7e645d9
generated_at: 2026-12-09T00:18:35.578201+00:00
model: claude-code:claude-sonnet-5-5
---

# tests/test_injection.py

## Purpose
Unit tests for the `repo.injection` module, which builds the text injected into editor-assistant context files (Claude, Copilot, Cursor). They cover the freshness note wording, routing rules, how Claude and Copilot blocks differ, inlining of graph-report highlights, and advertising of `2brain structure` commands.

## Key elements
- **`TestFreshnessNote`** checks `_freshness_note(head)`.
  - It must render an exact string telling readers to run a per-file `git diff --quiet <head> -- <file>` and `git status`.
  - An empty head returns `""`.
  - No `rev-parse HEAD` comparison language may appear. The docstring explains why: a HEAD comparison always fires once artifacts are committed.
- **`TestClaudeVsCopilotRouting`** checks the two block builders.
  - `_claude_inline` omits the `## Where to look` section and references the repo-context file through an @-import.
  - `_copilot_inline` keeps `## Where to look` inline, because Copilot and Cursor can't import.
- **`TestRoutingRules`** checks `_routing_rules(root, head=...)`.
  - A "First contact" rule appears only when both an overview page under the `llm-wiki` directory and a `<repo-name>_INDEX.md` page under `modules` exist in the repo's `.2brain` directory.
  - The graph report is never mentioned in routing.
- **`_GRAPH_REPORT_FIXTURE`** is a sample graph report with God Nodes, Hyperedges and Knowledge Gaps sections.
- **`TestGraphReportHighlights`** checks `_graph_report_highlights(root)`.
  - It emits `## Most-used code` entries such as `` `t` (217 edges) ``.
  - It emits `## Cross-cutting flows` as bullet titles taken from the hyperedges.
  - It returns `""` if the report is missing or has neither section.
- **`TestStructureCommandsAreAdvertised`** checks that the routing rules mention `2brain structure <repo-path> path`. It also checks that the `## Query` section of the file written by `write_repo_context(...)` lists the `overview`, `find`, `show` and `path` actions.

## Relationships
- It imports `injection` from the `repo` package (`from repo import injection`). `scripts/repo.py` is the listed graph neighbor, so the `repo` import presumably resolves there.
- It exercises these private helpers directly: `_freshness_note`, `_claude_inline`, `_copilot_inline`, `_routing_rules` and `_graph_report_highlights`. It also calls the public `write_repo_context`.

## Notes
- Tests build the `.2brain/...` layout in pytest's `tmp_path`. The directories used are `llm-wiki`, `modules` and `graphify-out`.
- `write_repo_context` is called with dummy arguments (`provider="p"`, `model="m"`, `index_revision="r"`, `index_chunks=0`, `memory_count=0`). The test reads the written file and splits it on `## Query`.
- Docstring labels such as C2, C5 and 3.1 refer to prior design decisions. The file doesn't define them.
