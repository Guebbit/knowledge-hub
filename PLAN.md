# PLAN — learn from Floorplan (options 2 and 3)

Source of the ideas: https://github.com/haydenschmitty/floorplan (MIT, Node, no deps).
Docs to read first: `docs/how-it-works.md`, `skills/floorplan/references/schema.md`.
Clone it into a scratch dir (do NOT vendor it into this repo).

## Working protocol (read this first)

Roles: the **worker** (you, the implementing instance) does the work. The **vice-manager** is the Claude session named `knowledge-hub-f0`. The human is asleep; do not wait for them.

- **Every question goes to the vice-manager**, via `SendMessage` to `knowledge-hub-f0`. First line = the question in one sentence, then options you see and your recommendation. Do not ask the human, do not use `AskUserQuestion`.
- The vice-manager answers by message. Keep working on an independent step while you wait.
- Make small reversible calls yourself (naming, where a helper lives). Ask when the answer changes behaviour, scope or a rule in this file.
- If a "Risk" or "verify" note in this plan fails, stop that step, write it under `## Findings`, message the vice-manager, and continue with an independent step.
- When a phase is committed, send the vice-manager a 3-line status: phase, commit hash, test result.
- Do not start Part 3 before the vice-manager says go.
- Run `make check` (ruff + pytest in a throwaway `.venv`, see `Makefile`) before every commit. It must be green. The pipeline itself (graphify, LLM calls) only runs through compose; the test suite does not need it. To try graphify's extractor, `podman run --rm --entrypoint python -v <dir>:/t:Z localhost/knowledge-hub_scripts:latest ...` works.

## Ground rules (from CLAUDE.md — non-negotiable)

- SOLID, one responsibility per function, nesting ≤ 3, prefer pure functions.
- No backward compat, no shims, no `@deprecated`. Replace, don't keep old paths.
- Every top-level declaration has a comment (what + why, short lines). One blank line between them.
- Every call into third-party code gets a comment (what, params, doc link).
- Everything runs through `docker compose` / `podman compose`. Exception: `2brain query`/`check` run on host (pure stdlib).
- Local Ollama with limited VRAM must keep working. Correctness over speed.
- `.2brain` / `.2repo` output is disposable. No migrations of old output.
- Run the test suite (`tests/`) after each phase. Commit per phase, message style: `Phase N: <what>`.

## Background (what exists today)

- Pipeline of layers under `.2brain/` (see `docs/2brain-internals.md`).
- Graph from graphify: `.2brain/graphify-out/graph.json`.
  - Shape: `nodes` (`id`, `label`, `source_file`, `community`, `community_name`, `metadata.kind`),
    `links` (`source`, `target`, `relation`, `confidence`).
  - Parsed defensively in `scripts/repo/llm_wiki.py` (`load_graph`, ~line 276).
- Staleness today is **whole-file content hash**:
  - wiki: `sha256` in page frontmatter (`llm_wiki.py` ~line 422)
  - architecture: codeboarding `fingerprint.json` (`scripts/repo/arch.py`)
  - modules: `scripts/repo/modules.py` (hasher ~line 322)
- Query: `scripts/repo/index.py` (`semantic_query`, TF-IDF) and `scripts/repo/layers.py` (`run_query`).

---

# PART 2 — borrow three ideas into our Python

Do these in order. Each is independently shippable.

## 2A. Signature fingerprints (skip LLM work when only a function body changed)

**Idea (from Floorplan `refresh.mjs`):** keep two fingerprints per file.
- `content`: hash of the whole file (detects any edit, rename, move).
- `signature`: hash of the file's *public shape* — exports/definitions, endpoints, doc comments.
  Edits inside function bodies do not change it.

Rules:
- content same → nothing to do.
- content changed, signature same → keep the existing wiki page / description (optionally bump its stored content hash).
- signature changed → regenerate.
- content hash found at a different path → treat as a rename: carry the page over.

**Where:** `scripts/repo/llm_wiki.py` only. One LLM call per file, so the saving is real. Do NOT touch modules/arch: the module tier already decides staleness by a digest of its members' *page texts* (`modules.py` `_member_digest`/`_stale_modules`), so unchanged wiki pages automatically mean unchanged module notes. The saving cascades for free.

**Code map (verified):**
- `_FRONTMATTER_KEYS` (line ~45) lists the page frontmatter keys; add `signature`.
- `_page_is_fresh` (~407) is today's freshness test: replace it.
- `_plan_pages` (~470) decides which pages to write; `_write_pages` (~481) writes them and the frontmatter.
- `_read_nodes` (~233) keeps only file paths and an id→path map. It drops labels and `source_location`, which the signature needs. Extend it or add a sibling that keeps them. Do not parse graph.json a second, separate way.

**Pages without a `signature` key** (all existing output): treat as STALE and regenerate. Generated output is disposable, so no migration (CLAUDE.md).

**Graph freshness gate (important, easy to miss):** the signature reads each declaration line at graphify's `source_location`. If the graph is older than the file, those line numbers point at the wrong lines of the new text, and the signature is garbage. So:
- Trust the signature path only when the graph is current for that file: graph.json `built_at_commit` equals the repo HEAD, and the file has no uncommitted changes.
- Otherwise fall back to content hash only (same behaviour as today).
- `2brain all` rebuilds the graph first, so it normally qualifies. A standalone `2brain wiki` after an edit usually does not, and that is correct: it just regenerates.
- Verify how graphify records the commit (`built_at_commit` exists at the top level of graph.json) and whether the graph is built from the working tree or from HEAD. If unclear, ask the vice-manager.

**Steps**
1. New module `scripts/repo/signature.py`, pure functions only:
   - `signature_of(path, text) -> str` — returns a stable hash.
   - Signature = hash of: the file's node labels (sorted, the file-level node excluded) + for each node the stripped text of the declaration line at its `source_location` + the doc-comment block directly above it (walk upward from the declaration while lines start with `*`, `/**`, `*/`, `//` or `#`, skip blank-free contiguous only). Never put the line *number* in the hash: body edits shift it.
   - Decided by the vice-manager: include the doc-comment block (wiki pages quote doc comments), accept the remaining gaps (multi-line signatures past the first line, interface/type body fields) and list them in the module comment.
   - Fallback when the graph has no nodes for the file, or the freshness gate below fails: content hash only. Never guess.
   - `signature_of(path, text, nodes)` takes the file text so it can read those lines. Keep it pure: no file or graph I/O inside.
2. Store `signature` next to `sha256` in the page frontmatter (`_FRONTMATTER_KEYS` in `llm_wiki.py`). Update the frontmatter reader/writer and the index tokenizer exclusion list (see the comment near `index.py:328`).
3. Replace the freshness test (`llm_wiki.py` ~line 422) with a function returning an enum: `FRESH | BODY_ONLY | RENAMED | STALE | MISSING`.
4. In the wiki run loop: `FRESH`/`BODY_ONLY` skip the LLM. `RENAMED` moves the page. `STALE`/`MISSING` regenerate.
5. Print a one-line summary at the end: `N fresh, N body-only (skipped), N renamed, N regenerated`.
6. Tests in `tests/test_signature.py` and extend the wiki tests: body-only edit skips, signature edit regenerates, rename carries the page, missing graph nodes fall back to content hash.

**Done when:** editing only a function body triggers zero LLM calls on the next `generate`; adding/removing/renaming a definition triggers exactly one for that file.

**Risk — CHECKED, see `## Findings`.** The assumption only half holds. Graph nodes are `{id, label, source_location}` with names only, so a label-only signature misses parameter, type, interface-field and doc-comment changes. Build the signature from the labels **plus the text of the declaration line at each node's `source_location`**, and never include the location number itself (body edits shift it). Step 1 above is amended accordingly: `signature_of(path, text, nodes)` takes the file text so it can read those lines.

## 2B. Validated LLM output with a "did you mean" retry loop

**Idea (from Floorplan `build.mjs`):** a validator checks what the model wrote against ground truth and returns errors *by name* with suggestions; the model fixes only those. This makes small local models far more reliable.

**Where (corrected after review):** NOT the module tier. `modules.py` splits files into modules deterministically (`select_modules`); the LLM only writes a prose body per module, so there is no assignment to validate. The structured LLM output we have is the **wiki page**: `_PAGE_PROMPT` in `llm_wiki.py` demands a fixed template. Wrap `_generate_page` (~line 360). Module bodies (`_write_bodies` in `modules.py`) may reuse the same loop later; not in this phase.

**Checks for a wiki page (all pure, all against data we already hold):**
1. Structure: starts with `# <rel_path>`; has `## Purpose`, `## Key elements`, `## Relationships`; no preamble before the title; whole page not wrapped in a code fence (the prompt forbids both).
2. Hallucinated symbols: every backticked identifier in `## Key elements` must occur in the file content. Not found → problem, suggestion = closest identifier in the file (`difflib.get_close_matches`).
3. Invented relationships: every file path mentioned in `## Relationships` must be one of the graph neighbors passed in the prompt. Not found → problem, suggestion = closest neighbor.
4. Empty or near-empty sections.

Start strict only on 1 and 2; make 3 and 4 return problems too but check on a real repo that they do not fire on good pages (false positives would burn LLM calls). Tune before enabling.

**Steps**
1. New module `scripts/repo/validate.py`:
   - `Problem`: frozen dataclass with `where` (section or field), `message`, `suggestion | None`.
   - `validate_page(text, rel_path, content, neighbors) -> list[Problem]`, pure.
   - `format_problems(problems) -> str`, pure: the correction request text.
2. In `llm_wiki.py`, `_generate_page`: call LLM → validate → if problems, send the prompt again **plus the previous answer and only the problem list**, once (constant `_MAX_CORRECTIONS = 1`) → validate again. If still invalid: keep the page but print a warning naming the problems. Do NOT fail the whole run over one imperfect page, and do not write a placeholder. (Decision: a wiki run of 400 pages must not abort on page 300. Ask the vice-manager if you disagree.)
3. Count corrections and unresolved pages; include both in the existing end-of-run summary (`WikiSummary`, ~line 426).
4. Tests in `tests/test_validate.py`: each check, suggestion text, one correction round happens, no second round, unresolved page is kept with a warning. Use a fake LLM (see how `tests/test_llm_wiki_graph.py` and `tests/test_providers.py` stub `call_llm`).

**Done when:** a page whose Key elements names a nonexistent symbol gets exactly one correction round that names the closest real symbol, and a good page costs zero extra calls.

## 2C. Structural `path` / `show` query over the graphify graph

**Idea (from Floorplan `query-cli.mjs`):** agents get a tiny structural lookup (`overview`, `find`, `show`, `path <from> <to>`) next to text search, so they can answer "how does X reach Y?" without grepping.

**Where:** new subcommands next to `query`, host-runnable (pure stdlib, per CLAUDE.md "Running this repo"). Wire in `scripts/repo/commands.py` and `scripts/main.py` the way `query`/`check` are wired.

**Steps**
1. New module `scripts/repo/graph_query.py`, pure functions over the already-loaded graph (reuse `load_graph` from `llm_wiki.py`; if it only returns files, extend it or add a sibling that keeps node ids, labels, communities and relations — do not parse graph.json a second way):
   - `overview(graph)` — node/edge counts, top communities by size with their names, most-connected files.
   - `find(graph, words, kind=None, limit=15)` — match on label/path/community name.
   - `show(graph, id_or_path)` — the node, its community, in/out edges grouped by relation.
   - `shortest_path(graph, a, b)` — BFS on the undirected adjacency; return the node/edge chain or `None`.
2. CLI: `2brain structure overview|find|show|path`. Output JSON by default (agents read it), `--pretty` for humans.
3. Add the commands to the generated `REPO_CONTEXT.md` query section so editor-injected assistants learn them (see `injection.py` / `layers.py`).
4. Tests in `tests/test_graph_query.py` using a small hand-built graph fixture: path found, path absent, ambiguous id, empty graph.

**Host constraint:** `query` and `check` run on the host with no container, pure stdlib (CLAUDE.md). `2brain structure` must too. Before wiring it, confirm that importing `repo.llm_wiki` (or whatever you import for `load_graph`) on the host pulls in nothing outside the stdlib. If it does, move the graph loading into a small stdlib-only module and have `llm_wiki` import from it. Look at how `main.py` decides host vs container for `query`/`check` and join that list.

**Done when:** `2brain structure path <fileA> <fileB>` prints the chain on a real repo (try vue-toolkit), and `REPO_CONTEXT.md` mentions the commands.

---

# PART 3 — experiment: visual map from our graph

This is an **experiment**. Timebox it. If step 3.0 shows the integration is a poor fit, stop and write the finding in `docs/` instead of forcing it.

## 3.0 Research (no code yet)

Floorplan's viewer reads its own `graph.json`, produced by `build.mjs` from a *scan* plus `architecture.json`. We have only read `references/schema.md` (the architecture file). We have **not** read the scan format or the viewer's `graph.json`.

1. Clone Floorplan, read `skills/floorplan/scripts/scan.mjs`, `scripts/build.mjs`, `assets/viewer.html`, `references/schema.md`.
2. Decide the cheapest target, in this order of preference:
   - **(a)** Emit the *scan* format and `architecture.json` and let Floorplan's own `build.mjs` produce the map. Least code on our side. Needs Node 18 in the container.
   - **(b)** Emit the final `graph.json` directly and reuse only `viewer.html` + `elk.bundled.js`.
   - **(c)** Build nothing; document why.
3. Write the decision and the field mapping (our node/link fields → theirs) at the top of `docs/graph-map.md`.

Licensing: MIT. If we copy any file (viewer, ELK is EPL-2.0), keep the license files and note it. Prefer not copying: fetch at generate time or document a manual step.

## 3.1 Converter

Only after 3.0 picked (a) or (b).

1. New module `scripts/repo/graph_map.py`, pure: `to_map_input(graph, modules, summaries) -> dict`.
   - Our communities (`community`, `community_name`) → Floorplan nodes. Source: parent/child by directory or by our module tier — pick whichever 3.0 shows maps cleanly.
   - File → node assignment by glob/path ownership (deepest wins), the same rule Floorplan documents.
   - Our wiki summaries become the descriptions. They do not exist for every file; leave blanks, never invent.
   - Edges: graphify `links` where `relation` is import/call-like. Do not pass `contains` edges.
2. Command `2brain map` that writes the output under `.2brain/map/`. Not generated by default; opt-in only.
3. Tests with a tiny fixture graph: mapping, orphans, empty graph.

## 3.2 Show it

- Serve or open the generated static HTML. Check whether it works from `file://` (Floorplan's own viewer ships a small `serve.mjs` — read why before deciding).
- No Ask bar, no agent integration in this pass. Out of scope.

**Done when:** `2brain map` on vue-toolkit produces a page you can open and click through. Record rough timing and node count in `docs/graph-map.md`.

---

## Out of scope (decided)

- Running Floorplan itself as a layer. It needs Claude Code/Codex as its AI, which breaks the local-Ollama-first rule and duplicates our layers.
- Request→endpoint matching and blueprints (PRD→map). Possible later; not now.
- Agent auto-detection table. Only worth doing if we add a fourth editor.

## Order and commits

1. 2A → commit `Phase 1: wiki skips body-only edits (signature fingerprints)`
2. 2B → commit `Phase 2: wiki pages are validated and corrected once`
3. 2C → commit `Phase 3: 2brain structure path/find/show/overview`
4. 3.0 → commit docs only
5. 3.1–3.2 only if 3.0 says go

If a step's "risk to check" fails, stop that step, write what you found at the bottom of this file under `## Findings`, and move on to the next independent step.

## Findings

### 2A assumption check (done before handoff)

Method: ran graphify 0.9.13's real extractor (`graphify.extract.extract`, inside `localhost/knowledge-hub_scripts`) on one TypeScript file and six edited variants, comparing the per-file nodes with the file-level node (label = filename) excluded.

| edit | node labels | labels + `source_location` |
|---|---|---|
| body only (lines added, expressions changed) | same | **differs** (later definitions shift down) |
| parameter added + return type changed | same | same |
| interface field added | same | same |
| doc comment changed | same | same |
| function renamed | differs | differs |
| new definition added | differs | differs |

Conclusions:
- Body edits leave the labels untouched, so they never trigger a rerun. Good.
- Adding, removing or renaming a definition is caught. Good.
- Parameter, type, interface-field and doc changes are **not** caught by labels alone. Real gap.
- `source_location` must be left out of the signature, or every body edit that adds a line looks like a change.
- Graph nodes have no params, types or doc text, only `id`, `label`, `source_location`, `_origin`, `file_type`.
- In the existing vue-toolkit graph, `metadata` is absent on the nodes sampled. Do not rely on it.

Decision encoded above: signature = sorted labels + the stripped text of the declaration line at each node's `source_location`. Known remaining gaps, to document in the module comment:
- multi-line signatures beyond the first line;
- interface/type body fields;
- doc comments.

Accepting those gaps is a judgement call. If wiki summaries often quote parameters or doc text, the alternative is to include the doc-comment block above each declaration line too. Cheap to add: walk upward from the declaration line while lines start with `*`, `/**` or `//`. Test on a real file before choosing.

Not yet checked: languages other than TypeScript, and the Python and Markdown nodes (`file_type` `concept` and `document` exist in the graph, with `_origin` absent). For those, fall back to content hash.

### 2A graphify commit gate (verified by worker)

- `graph.json` carries top-level `built_at_commit` (HEAD at build time). Graphify parses the **working tree**, not HEAD, so a dirty file is read as-is and the commit alone does not prove the lines match.
- `source_location` is a string like `"L42"`. File-level nodes have `metadata.kind == "file"` and label = filename; they are excluded.
- Gate implemented in `llm_wiki.trusted_declarations`: commit == HEAD and file not in `git status --porcelain -z`. Extra tripwire in `signature.py`: if the line at a node's location does not contain the label's identifier, the whole file falls back to the content hash.
- Not verified on a real graphify run in this session (container not started): non-TypeScript languages fall back via the tripwire when labels do not appear on the declaration line.

### 2B status (worker)

- `validate.py` implements all four checks. Update (Phase 7): all four now trigger the one correction round (the `_ENFORCED_KINDS` filter is gone), the summary prints a `check <kind>: flagged N of M pages` line per flagged kind, and a run on a local model under 14B prints a weak-model warning. The relationship and empty-section false-positive rate is still unmeasured on a real model; the summary counts are how to measure it.
- To check on the morning run: false positives from SYMBOL, e.g. a model backticking a language type or keyword (`Promise`, `void`) that does not occur in the file. Watch the `corrected`/`unresolved` counts in the `LLM Wiki :` summary line. If they are high on good pages, loosen `check_symbols` before enforcing more.
- Unresolved pages are kept and warned about, per the plan's decision.

### 2A real graphify check (worker, graphify 0.9.13 in `localhost/knowledge-hub_scripts`)

Ran the real extractor on a small Python file and Markdown file, fed the nodes through `signature_of`:

| edit (Python) | signature |
|---|---|
| body only, lines added (later `L` numbers shift) | same |
| body only, return value changed | same |
| parameter added | differs |
| comment above a def changed | differs |
| method renamed | differs |

- Python nodes: `source_location` = `L<n>` of the `def`/`class` line, file node label = filename, `metadata` is `null` (no `kind`): the file node is excluded by the label == basename rule, as designed. No fallback was triggered; none was wrong.
- Markdown: nodes are headings (`file_type: document`). Pages are never generated for prose (`is_prose`), so the signature path does not apply. Not a risk.
- Known gap confirmed, as documented: a Python docstring edit (below the `def`) is **not** seen, so such an edit keeps the old page. Accepted.
- Not checked: JS/TS beyond the earlier finding, Go, Rust, etc.
