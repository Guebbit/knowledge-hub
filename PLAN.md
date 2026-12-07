# PLAN — make 2brain hold up on a big repo

Goal: fix what would waste or spoil a ~20 h first run on a large repo.
Origin: the review of `.2brain/` on this repo (2026-11-14).

Rule of thumb behind the order below:
- A wiki page is rebuilt only when its own source file changes.
- So anything baked into a page (graph, neighbours, prompt, file view) must be right BEFORE the big run.
- Things built from pages (overview, modules, map) are cheap to redo afterwards.

Design principle: **universal, not tuned to one repo.**
- The first big target is a Node repo, but nothing here may assume a language or framework.
- Language-specific code (import resolvers, declaration finders, default scope patterns) is a plug-in per language family.
- Every plug-in degrades gracefully: an unknown language falls back to the generic path, never crashes.
- Every gap is visible: coverage lines per extension (§1), `view:` stamps (§3), per-category scope counts (§4),
  arch language preflight (§7c). No silent "it just didn't work".

## Ground rules (from CLAUDE.md — non-negotiable)

- SOLID, one responsibility per function, nesting ≤ 3, prefer pure functions.
- No backward compat, no shims, no `@deprecated`. Replace, don't keep old paths.
- Every top-level declaration has a comment (what + why, short lines). One blank line between them.
- Every call into third-party code gets a comment (what, params, doc link).
- Third-party software: pinned, audited, boxed (see CLAUDE.md). A patch or pin bump needs a fresh audit.
- Everything runs through `docker compose` / `podman compose`. Exception: `2brain query`/`check` on host.
- Local Ollama with limited VRAM must keep working. Correctness over speed.
- `.2brain/` output is disposable. No migrations of old output.
- `make check` green before every commit. Commit per section: `Phase N: <what>`.

## Measured baseline (this repo, commit b0b0ef6)

- Wiki: median 18 s/page, p90 30 s (qwen 27B, local) → 20 h ≈ 4,000 pages.
- Arch (CodeBoarding): 5.5 s/file.
- Graph: 78 of 174 internal file imports missing.
- Truncation: 21 of 93 files over the 12,000-char cap.
- Tests: 27 of 75 wiki pages (36%).

---

## 1. Graph import coverage + page invalidation

> Sources read: graphify 0.9.13 from the built image `localhost/knowledge-hub_scripts`, plus downloaded
> `graphifyy==0.9.13` and `0.9.108` (latest) wheels — read only, never run.

### 1.1 What the measurement shows

- Re-measured with graphify 0.9.13's own AST pass, offline, in the image, repo mounted read-only.
- Ground truth: stdlib `ast`, resolving against `scripts/` and `patches/codeboarding` (same roots as pytest).
- **189 intra-repo Python file imports expected, 102 present, 87 missing.**
  - 82 of 87 are `from <pkg> import <module>`.
  - 5 are lost because graphify stores the graph undirected (R5).
- Some of the earlier "78 missing" were staleness: `layers.py` imports of `start_page` / `repo.vault` are uncommitted.
- **graphify also adds WRONG edges:**
  - `arch.py → scripts/repo.py`: `from repo import llm_wiki` matched the file `scripts/repo.py` by its bare name.
  - `scripts/repo.py → repo_map_command`: an LLM concept node from `docs/graph-map.md` hijacked `from repo.map_command import …`.

### 1.2 Root cause in graphify 0.9.13

| # | Where | What goes wrong |
|---|---|---|
| R1 | `graphify/extractors/resolution.py:1580-1597` `_resolve_python_module_path` | Absolute imports tried only at `<scan root>/<module>`. Nested source roots (`scripts/`, `src/`) never tried. |
| R2 | `resolution.py:1644-1659`, `:936-945` (#1146 submodule pass) | The pass that turns `from pkg import mod` into a file edge only runs if R1 resolved `pkg` → never fires here (0 `submodule_import` edges in graph.json). |
| R3 | `graphify/extract.py:252-266` `_import_python` | Fallback edge targets a dotted-name id, not a file; ignores imported names. |
| R4 | `graphify/build.py:599`, `:640-658` (`norm_to_id` + `_old_file_stems`) | Dotted id matched against stem aliases only when unique → `repo.graph_data` works by coincidence; breaks for `from pkg import mod`, 3+ levels, colliding stems. Exact id matches win → concept nodes steal edges. |
| R5 | `build.py:490` (`nx.Graph()`, undirected), `:746` | A→B and B→A with the same relation keep only the first → cycles lose a direction. Still true in 0.9.108. |

Unresolved edges are dropped silently at `build.py:694-697`.

### 1.3 Does a newer graphify fix it?

- **Python: mostly, in 0.9.108** — nested `sys.path` roots (#2072), #1146 fires, wrong `pkg.py` edges removed (#3777), `__init__` (#3729), namespace packages.
- **JS/TS: partly** — tsconfig `references` (create-vue, #3745), `jsconfig.json`, package.json `#imports`, `@/` fallback without tsconfig.
- **Still missing in 0.9.108:** Vite `resolve.alias`, `.vue` in extension/index probing, auto-imports, Nuxt aliases without `.nuxt/` on disk, the undirected collapse (R5).
- **Bump cost:** 95 releases of drift (`extract.py` 4.9k → 13.6k lines); full audit per CLAUDE.md;
  our dedup patch anchor is gone (`dedup.py` rewritten) → `patches/graphify/apply.py` would fail the build; CLI/env/sidecar re-check.

### 1.4 Support by language

✅ works · ⚠️ partly · ❌ no. "Post-pass" = the recommendation below.

**Python**

| Case | 0.9.13 | 0.9.108 | Post-pass |
|---|---|---|---|
| `from .mod import X` | ✅ | ✅ | ✅ |
| `from . import mod` | ✅ | ✅ | ✅ |
| root package, `from pkg.mod import X` | ✅ | ✅ | ✅ |
| nested root, `from pkg.mod import X` | ⚠️ 2 levels, by coincidence | ✅ | ✅ |
| nested root, **`from pkg import mod`** | ❌ (the main failure) | ✅ | ✅ |
| `import a.b.c` | ⚠️ | ✅ | ✅ |
| tests importing via pytest `pythonpath` | ❌ | ⚠️ unsure (walk-up only tries ancestors) | ✅ |
| `__init__` re-export to `pkg/impl.py` | ⚠️ edge to `__init__` only | ⚠️ | ✅ |
| namespace package | ❌ | ✅ | ✅ |
| `importlib.import_module("literal")` | ❌ | ❌ | ✅ |
| computed `import_module(name)`, runtime `sys.path` tricks | ❌ | ❌ | **❌ not solvable** |

**TS / JS / Vue**

| Case | 0.9.13 | 0.9.108 | Post-pass |
|---|---|---|---|
| relative, ext-less; `.js` that is `.ts` | ✅ | ✅ | ✅ |
| `./Foo.vue` (explicit) | ✅ | ✅ | ✅ |
| `./Foo` → `Foo.vue`; folder → `index.vue` | ❌ | ❌ | ✅ |
| tsconfig `paths` (local `extends`) | ✅ | ✅ | ✅ |
| `paths` in a referenced config (create-vue `tsconfig.app.json`) | ❌ | ✅ | ✅ |
| `jsconfig.json` | ❌ | ✅ | ✅ |
| `extends` from an npm package (`@vue/tsconfig`) | skipped | skipped | skipped (normally no `paths`) |
| Vite `resolve.alias` | ❌ | ❌ | ⚠️ literal forms only; **computed aliases not solvable** |
| Nuxt `~` `@` `~~` `@@` | ⚠️ only with `.nuxt/tsconfig.json` on disk | same | ✅ Nuxt defaults when `nuxt.config.*` exists |
| package.json `#imports` | ❌ | ✅ | ✅ |
| workspace packages | ✅ | ✅ | keep graphify's |
| barrel `index.ts` (`export *`, `export {X} from`) | ⚠️ edge to barrel only | ⚠️ | ✅ + edges to defining files |
| `import()`, `require()`, lazy routes, `defineAsyncComponent` | ✅ | ✅ | ✅ |
| unplugin-vue-components / auto-import | ❌ | ❌ | ⚠️ exact with committed `components.d.ts` / `auto-imports.d.ts`; else a guess (INFERRED) |
| Nuxt auto-imports (`components/`, `composables/`, `utils/`) | ❌ | ❌ | ⚠️ from `.nuxt/*.d.ts` or naming rules; **layers / modules / custom `dirs` not solvable** |
| global `app.component('X', …)` used only in templates | ❌ | ❌ | **❌ not solvable** |
| `virtual:*`, `#app`, `#build`, `?raw`, CSS, assets | external | external | ignored |

**Other languages:** keep relying on graphify. The post-pass prints a coverage line per extension, so a gap shows on the first run.

### 1.5 Options

| Option | Pros | Cons |
|---|---|---|
| (a) patch graphify's resolver | fixes at source | anchors in 3 near-daily-changing files; anchors die on bump (see dedup); still no Vite/auto-import/`.vue` |
| (b) bump to 0.9.108 | upstream Python + part of TS | full audit, dedup patch rethink, CLI re-check; still misses Vite/Nuxt/auto-imports/`.vue`/cycles; edges shift every bump → page churn |
| **(c) our own post-pass on `graph.json`** | same result every run; graphify-version-independent; stdlib; covers every solvable case; no new third-party code → no audit | we own the resolvers; TS via regex, not a parser |
| (d) SCIP / LSP indexer | compiler-grade | new pinned third-party + audit; scip-typescript skips `.vue`; slow/heavy on big repos; CodeBoarding's LSPs run after the wiki |
| (e) dependency-cruiser / madge | mature for JS | new third-party + audit; weak Vite; JS only |

### 1.6 Recommendation: (c)

- 2brain owns file-level import edges for Python and JS/TS/Vue.
- **Python: strip and replace** graphify's `.py` file-level `imports` / `imports_from` edges (provably wrong in places).
- **JS/TS/Vue: add only** (graphify's path-resolved JS edges are rarely wrong; fill the gaps).
- graphify bump (b): separate later task with its own audit. Afterwards, re-measure; open question then whether to keep our Python resolver.
- Not (a).
- Bonus: edges we own don't move on a graphify bump → the page-context hash (1.8) stays stable.

### 1.7 Implementation: import edges

New package `scripts/repo/import_graph/` (stdlib only, host-safe):

1. `model.py` — `ImportEdge(importer, target, line, kind)`; `kind` ∈ `import`, `reexport`, `dynamic`, `auto`.
2. `python_imports.py`
   - `package_roots(files)`: every non-package dir directly holding a package/module → index name → root(s).
   - `python_edges(repo, rel_path, index)` via `ast`: `ImportFrom` (with `level`, names that are submodules), `Import`,
     `__init__` re-exports followed to the defining module, literal `import_module`.
   - A package dir beats a same-named `.py` in the same root (`scripts/repo/` beats `scripts/repo.py`, as Python does).
   - Several roots: the one that is an ancestor of the importer wins, else skip as ambiguous. Syntax errors → skip file.
3. `js_specifiers.py` — specifiers from `.ts .tsx .js .jsx .mjs .cjs .mts .cts .vue` (`<script>` blocks only);
   comments stripped first; static import/export-from, `require`, `import()`, `import x = require()`; template literals skipped.
4. `js_resolve.py` — `JsResolver(repo)`: nearest tsconfig/jsconfig (JSONC, local `extends`, `references`),
   package.json `imports`, literal `vite.config.*` aliases, Nuxt defaults; probing incl. `.vue`, `index.vue`, `.js`→`.ts`.
5. `barrels.py` — export table per file; named imports followed through barrels to the defining file (`reexport`).
6. `stamp.py` — `stamp_import_edges(graph_path, repo) -> ImportStampReport`:
   - map `source_file` → file node (label == basename, graphify's rule);
   - strip every edge with `context` starting `2brain-`, strip graphify's Python file-level import edges;
   - add ours: `relation: imports_from`, `confidence: EXTRACTED` / `confidence_score: 1.0` (INFERRED / 0.8 for `auto`),
     `context: 2brain-import | 2brain-reexport | 2brain-auto`, `source_file`, `source_location: L<n>`, `weight: 1.0`;
   - both directions of a cycle (works around R5);
   - targets not in the graph skipped (scope/ignore still hold);
   - idempotent: always strip, then rebuild.
7. `coverage.py` — per extension: share of code files with ≥ 1 outgoing file import edge; count of unresolved alias-looking specifiers (`@/`, `~/`, `#`).
8. Wiring: `scripts/repo/graphify.py` `run_graphify` calls `_stamp_imports(repo_path)` right after `_stamp_names`; prints report + coverage lines.
   (`graphify update` keeps edges from unchanged files — harmless, we strip and re-add every run.)
9. Separate commit: `auto_imports.py` — maps from `components.d.ts`, `auto-imports.d.ts`, `.nuxt/*.d.ts` or Nuxt dir conventions;
   scans `<template>` tags (PascalCase + kebab-case) and script identifiers; kind `auto`, INFERRED.
10. No image rebuild needed: `./scripts` is mounted read-only.

### 1.8 Page invalidation

**Key:** a page is STALE when `source_sha256` differs OR `context_sha256` differs.
- `context_sha256` = sha256 of the exact rendered graph-context block in the prompt (`\r\n`→`\n`, trailing spaces stripped).
- Section 2's `render_graph_context` decides the content. Anything not in the block can't make a page stale.
- Hashing rendered text, not structured items: one function, no version constant to bump.
  Trade-off: a block-format change regenerates every page — intended, the prompt changed.

**`scripts/repo/llm_wiki.py`:**
- `_FRONTMATTER_KEYS` = `source, source_sha256, context_sha256, generated_at, model, view` (`sha256` renamed; no shim; `view` from section 3).
- `PagePlan` gains `context_block`, `context_hash`, computed once in planning; `_generate_page` prompts with that same block.
- `classify_page(stored, source_hash, context_hash)` → FRESH / STALE_SOURCE / STALE_CONTEXT / MISSING.
- RENAMED carried only if content hash matches AND stored `context_sha256` equals the new one.
- **Plan every page candidate every run** (hashing only, O(files), no LLM). Replaces git-diff selection.
- **Delete:** `_NEIGHBOR_HOPS`, `expand_neighbors`, `_select_targets`, `_missing_pages`, `generate(changed_files=)`.
- Summary: `K regenerated (S source, C context)`; plan run prints the reason per page.

**`scripts/repo/commands.py`:**
- Remove the git-baseline branch of `_resolve_changed`; `target_files` stays as a plain filter (`only=`), no expansion.
- Remove `run_wiki(baseline=)` and `prior_head` in `run_all`.
- Then delete `baseline_changed_files` / `changed_files_since_commit` from `state.py` if unused (grep first).

**Why 2-hop expansion goes:** the prompt never includes a neighbour's content, only the block.
An edit inside X can't make Y's page wrong unless Y's block changes — which the hash already catches.

**Docs:** `docs/2brain.md:277-278, 314, 327`; `docs/2brain-internals.md:162, 349` (§3b "graph closure");
`scripts/repo.py:17` help text; `llm_wiki.py` module docstring.

### 1.9 Tests

- `test_import_graph_python.py` (tmp repo shaped like this one: `scripts/repo.py` + `scripts/repo/__init__.py` + `scripts/shared/config.py` + `tests/`):
  `from shared import config` → `config.py`; `from repo import llm_wiki` → `repo/llm_wiki.py`, **not** `repo.py`;
  relative, `from . import x`, 3-level dotted; `__init__` re-exports; two same-named roots (nearest / skipped); syntax error skipped.
- `test_import_graph_js.py`: ext-less, `.js`→`.ts`, `Foo.vue`, ext-less→`.vue`, `index.vue`; tsconfig `extends` + `references`,
  jsconfig, JSONC; Vite literal aliases (both forms); Nuxt 3 vs 4 `~`/`@`; `#imports`; barrels; `import()`, `require()`;
  commented-out imports and bare packages ignored.
- `test_import_graph_stamp.py`: idempotent; removed import → removed edge; graphify's wrong Python edge removed, its TS edge kept;
  out-of-graph targets skipped; both cycle directions; readable by `graph_data.load_model` and `llm_wiki.load_graph`.
- `test_generate_layers.py` (rename `TestTheHashDecidesFreshness`): context-only change → regenerated (`context`);
  reordered graph.json → no regen; unrendered edge → no regen; body edit in X does **not** regenerate importer Y;
  page without `context_sha256` → STALE; rename with same/different context; plan reasons; `target_files` filter.
- `test_llm_wiki_graph.py`: delete `TestExpandNeighbors`.

### 1.10 Verification

1. `make check`.
2. `2brain graph .`, re-run the coverage measurement.
   - **0 missing** Python intra-repo imports (~174 scripts-only, ~189 incl. tests + patches).
   - **0** Python file→file import edges without a matching import statement.
3. `2brain wiki . --plan` → almost every page STALE (context); run it.
4. Plan again → nothing to regenerate.
5. `2brain graph .` again (LLM pass reshuffles), plan → **still 0** (the key doesn't churn).
6. Body edit in `scripts/shared/utils.py` → only that page listed.
7. `layers.py.md` now cites `graph_query` and `start_page`.
8. Big repo: `2brain graph` first, read the per-extension coverage lines BEFORE the wiki run.

### 1.11 Risks / open questions

- One full regeneration is unavoidable (no page has `context_sha256`). Decided: no `--restamp` migration (CLAUDE.md);
  the big repo's first run is a full run anyway.
- TS parsed by regex: template-literal specifiers and odd syntax are reported as unresolved, never guessed.
- Vite config is code: literal aliases only.
- Auto-imports without a committed `.d.ts` are a guess → kept separate as INFERRED.
- graphify's report sees our edges on the next `graphify update` → GRAPH_REPORT communities may shift slightly. Acceptable.
- Go / Java / C# / PHP / Rust: coverage depends on graphify; add an `import_graph/` module only if the coverage lines show a gap.
- A graphify bump later needs a fresh audit and a dedup-patch rewrite (0.9.13 anchor gone in 0.9.108).
- Unsure: whether 0.9.108 covers the pytest-`pythonpath` case (read only, not run).

---

## Cross-section decisions (1 ↔ 2)

- **Function name and owner:** `render_graph_context` is defined by section 2 (`file_links.py`, from `FileLinks`);
  section 1 hashes its output into `context_sha256`. Frontmatter key names are section 1's (`source_sha256`, `context_sha256`), not `graph_context`.
- **INFERRED edges in the hashed block — the two agents disagreed:**
  - section 1: EXTRACTED only (fear: LLM-pass churn);
  - section 2: also AST-origin INFERRED ≥ 0.8 (most `calls` evidence is INFERRED 0.8).
  - **Decision: section 2's filter.** The churn comes from LLM semantic nodes, and the `_origin == "ast"` rule already excludes them;
    AST-derived INFERRED edges are deterministic for the same source. Cost: a graphify pin bump may change them → pages regenerate on a bump (rare, audited anyway).
- **Hub churn (section 1's risk):** solved by section 2 — inbound file names stay out of the hashed block (count bucket + top-5 symbols only).
- **Auto-import edges** (INFERRED 0.8, `2brain-auto`) pass section 2's filter and render with the `(inferred)` tag. Precision is the only open question.
- **Planning every page every run** (section 1) is what lets section 2's `_refresh_relationships` reach every page.

---

## 2. Wiki Relationships: from guesses to facts

### TL;DR

- **Recommendation: (d) "facts in, facts out".**
  - `## Relationships` is rendered from the graph by code, never by the LLM.
  - The LLM still gets a compact, labelled facts block as input, so Purpose / Key elements are informed by real links.
- The LLM writes only Purpose, Key elements, Notes.
- The section is re-rendered every run at zero LLM cost → new callers appear without regenerating the page.
- The hashed "graph-context block" (section 1's freshness key) is the LLM's facts input, NOT the rendered section.

### Root cause (verified)

1. **Alphabetical 15.** `llm_wiki._generate_page`: `ranked = sorted(neighbors)[:15]`.
   - On a hub, the 15 shown are whatever sorts first.
   - Real bug: `validate_page(..., set(ranked))` checks only those 15 →
     a correct mention of neighbour #16 is flagged "not a neighbour" and the correction round strips it.
2. **Bare paths.** No relation, no direction, no symbols. The model guesses what each link means.
3. **Inbound links are invisible.** For "X uses this file", the caller's code is not in the prompt.
   Any "how a caller uses it" prose is invented.
   Evidence: `graph_query.py.md` claims `commands.py` and `llm_wiki.py` use it — neither does.
4. **No edge filtering.** `_build_adjacency` takes every relation:
   - graphify's semantic-pass edges are LLM-made, flap between runs, and have no `_origin` on their nodes —
     yet are still labelled `EXTRACTED`. Verified: `scripts/repo.py imports_from docs/graph-map.md` (EXTRACTED, wrong).
   - `uses` INFERRED 0.5 = graphify links every class to every imported name in its file
     (154 cross-file, e.g. `_SubtopicContext uses UserError`).
   - Test files mixed in with real callers.
5. **Missing edges** (section 1): the real caller `layers.py` and `tests/test_graph_query.py` are absent.
6. **Validator checks names, not claims.** "commands.py calls the four functions" passes if `commands.py` is a neighbour.
   Every flagged page costs a full second LLM call.
7. **Staleness.** Freshness = source sha256 only → a new caller never shows on the callee's page.

### Graph facts that shape the design (measured on this repo)

| Fact | Consequence |
|---|---|
| Cross-file `calls` are mostly INFERRED 0.8 (247) vs EXTRACTED (61) | "Drop INFERRED" would drop nearly all call evidence. Keep ≥ 0.8. |
| INFERRED score is fixed per relation (calls 0.8, uses 0.5, references 0.7) | A score threshold = a relation filter. |
| Semantic nodes have no `_origin`; AST nodes have `_origin: "ast"` (2,208 vs 229 here) | `_origin` is the only reliable LLM-edge discriminator; confidence is not. |
| `imports_from` targets the file node, not symbols | Symbols come from `calls` / `references` (`context`: parameter_type, return_type…). |
| `source_location` shifts on every edit above the line | Never hash line numbers. |

### Options compared

| | (a) LLM, ranked+labelled input | (b) graph-rendered section only | (c) hybrid: rendered list + LLM "why" per edge | **(d) facts in, facts out** |
|---|---|---|---|---|
| Accuracy | better, still free text; inbound "how" invented | exactly the graph | outbound why grounded; inbound why invented | exactly the graph; Purpose/Key elements use real facts |
| Output tokens (the slow part on 27B) | same + longer bullets | −100 to −600/page | +~25/edge (~+600 for 25 edges) | −100 to −600/page |
| Input tokens (cheap prefill) | +150–600 | 0 | +300–800 | +100–500 |
| Correction rounds (~1–2 min each on 27B) | still common | none for relationships | more (new format) | rare (one narrow check) |
| Hub, 200+ neighbours | LLM writes a long list or drops rows | capped rows + summary row | must cap why-lines; slow | capped rows + summary row |
| Stale on a new caller | yes | no | half | no |
| Hash-stable | no | yes | no | yes |

- (e) Drop the section, rely on `2brain structure show`: pages stop being self-contained and the index loses relationship terms. Rejected.

Prior art:
- **aider repo-map**: tree-sitter defs/refs → PageRank → cut to budget → rendered by code.
  Take: rank by evidence, render by code, cap.
  Don't take global PageRank for this: any edge change reshuffles ranks and breaks the freshness hash.
- **Sourcegraph / SCIP "Find references"**: grouped by file with counts, no LLM. Relationships are a query result, not prose.
- **RepoAgent (OpenBMB)**: static who-calls-me facts into the prompt (good); also pastes caller code (too big for 32k local).

### Recommendation: (d)

LLM writes: Purpose, Key elements, Notes.
Code renders: `## Relationships`, always last.

**Edge filter** — a cross-file edge counts only if:
- relation ∈ `{imports_from, imports, calls, indirect_call, references, inherits, implements}`
- confidence ≠ `AMBIGUOUS`
- `EXTRACTED`, or `confidence_score >= 0.8` (drops `uses` 0.5)
- both endpoint nodes have `_origin == "ast"` (fallback when no `_origin` anywhere: `file_type == "code"`)
- both endpoint files are in the documented set

**Labels:**
- Three groups: **Uses** (outbound) · **Used by** (inbound, non-test) · **Tested by** (inbound from tests).
- Test detection by path: segment in `{tests, test, __tests__, spec}` or `test_*`, `*_test.*`, `*.test.*`, `*.spec.*`, `conftest.py`.
  Reuse `_TEST_DIR_NAMES` from `modules.py` (move it into the new module).
- Symbols: outbound = target node labels; inbound = this file's symbols the caller hits. Strip leading `.` on methods.
  `imports_from` adds no symbol; it shows as the word "imports".
- An INFERRED edge is "corroborated" when an EXTRACTED edge links the same two files.
  Rows with only uncorroborated INFERRED evidence are tagged `(inferred)`.

**Ranking** (pure, local, deterministic):
1. Evidence tier: 0 = EXTRACTED imports/inherits · 1 = other EXTRACTED · 2 = INFERRED only.
2. More distinct symbols first.
3. More edges first.
4. Path ascending (tie-break).

**Caps:**

| Group | Cap | Beyond the cap |
|---|---|---|
| Uses | 15 rows | `… and N more` |
| Used by | 10 rows | `… and N more. Most-used here: sym (k files) …` (top 5) |
| Tested by | 5 rows | `… and N more` |
| Symbols per row | 5 (by edge count, then name) | `+N more` |

**Two strings from one model:**

| String | Reader | Hashed? | Contains |
|---|---|---|---|
| `render_graph_context(links)` | LLM prompt | **yes** — section 1's freshness key | outbound rows + symbols; inbound only as a count bucket + most-used own symbols (no inbound file names) |
| `render_relationships(links)` | the page | no — re-rendered and spliced every run | everything, exact counts |

Why inbound file names stay out of the hashed block:
- A hub with 212 callers would otherwise regenerate (expensive LLM call) whenever anyone adds an import.
- The model can't see callers' code anyway; names would only invite invented prose.
- The rendered section shows them for free.

Hashed-block stability rules:
- No line numbers, timestamps or scores.
- Rows in ranking order, path tie-break; symbols sorted within a row.
- Inbound count as a bucket: `none found`, `1`, `2–5`, `6–20`, `21–100`, `over 100`.
- Most-used symbols = top 5 by file count, rendered **sorted by name** (only set membership changes the hash).
- AST edges only → a new semantic pass never changes the block.
- No `(inferred)` tags in the hashed block.

### Example (real data, current graph.json)

`scripts/repo/graph_query.py` — hashed facts block (LLM input):
```
Graph facts for scripts/repo/graph_query.py (from static analysis; authoritative):
Uses (1 file):
- scripts/repo/graph_data.py: imports; references Graph, GraphEdge, GraphNode
Used by: none found
Tested by: none found
```

Same file's section after section 1's import fix (expected):
```markdown
## Relationships

_Generated from the dependency graph, not written by the model._

**Uses** (1 file)
- `scripts/repo/graph_data.py`: imports; references `Graph`, `GraphEdge`, `GraphNode`

**Used by** (1 file)
- `scripts/repo/layers.py`: imports; calls `find()`, `overview()`, `path()`, `show()`

**Tested by** (1 file)
- `tests/test_graph_query.py`: imports; calls `find()`, `overview()`, `path()`, `resolve()`, `show()`
```
(Symbols appear only if graphify resolves `graph_query.overview(...)` attribute calls; otherwise the rows read `imports` — still true.)

`scripts/repo/graph_data.py` — section from today's real inbound data:
```markdown
**Used by** (6 files)
- `scripts/repo/llm_wiki.py`: imports; calls `edge_endpoints()`, `node_id()`, `node_path()`, `raw_edges()`, `raw_nodes()` +1 more
- `scripts/repo/graph_query.py`: imports; references `Graph`, `GraphEdge`, `GraphNode`
- `scripts/repo/layers.py`: imports; calls `load_model()`; references `Graph`
- `scripts/repo/map_command.py`: imports; calls `load_model()`; references `Graph`
- `scripts/repo/graph_labels.py`: imports; calls `read_graph_data()`
- `scripts/repo/graph_map.py`: imports; references `Graph`

**Tested by** (2 files)
- `tests/test_graph_query.py`: imports; calls `load_model()`, `parse_graph()`; references `Graph`
- `tests/test_graph_map.py`: imports; calls `parse_graph()`
```
Its hashed block:
```
Graph facts for scripts/repo/graph_data.py (from static analysis; authoritative):
Uses: none found
Used by: 6–20 files
Most-used here: Graph, GraphEdge, GraphNode, load_model, read_graph_data
Tested by: 2–5 files
```

Hub shape (illustrative):
```markdown
**Used by** (212 files, top 10 shown)
- … 10 rows …
- … and 202 more. Most-used here: `config` (180 files), `die()` (41), `slugify()` (12), `UserError` (9), `now_iso()` (7)
```

### Implementation

**Step 1 — `scripts/repo/graph_data.py`**
- `GraphNode`: add `origin` (from `_origin`), `file_type`.
- `GraphEdge`: add `confidence` (default `"EXTRACTED"`), `score` (default `1.0`).
- Parse defensively in `_parse_node` / `_parse_edge`. `graph_query.py` unchanged.

**Step 2 — new `scripts/repo/file_links.py`** (pure, stdlib, host-safe)
- `is_test_path(path)` — `_TEST_DIR_NAMES` moves here; `modules.py` imports it.
- `is_link_edge(edge, src, dst, has_origin)` — the filter above.
- `Link` (frozen): `other`, `kinds`, `symbols: tuple[(name, edges)]`, `edges`, `tier`, `corroborated`.
- `FileLinks` (frozen): `path`, `uses`, `used_by`, `tested_by` (ranked), `used_by_total`, `tested_by_total`, `hot_symbols`.
- `build_file_links(graph, files) -> dict[str, FileLinks]` — one pass over edges, O(E).
- `rank_key(link)`, `fan_in_bucket(n)`.
- `render_graph_context(fl) -> str` (hashed), `render_relationships(fl) -> str` (page).
- Constants: `_MAX_USES_ROWS=15`, `_MAX_USED_BY_ROWS=10`, `_MAX_TESTED_BY_ROWS=5`,
  `_MAX_SYMBOLS_PER_ROW=5`, `_MAX_HOT_SYMBOLS=5`, `_MIN_INFERRED_SCORE=0.8`, `_LINK_RELATIONS`.

**Step 3 — `scripts/repo/llm_wiki.py`**
- `_PAGE_PROMPT`: remove `## Relationships`; `{neighbors}` → `{graph_context}`; add rule:
  "Do not write a Relationships section; it is generated. Name another file only if it appears in the graph facts or the file content."
- `generate`: `graph = load_model(...)` once; `links = build_file_links(graph, set(candidates))`; pass down.
  Keep `load_graph` / adjacency for modules, arch, index.
- `_generate_page(repo, rel_path, fl, known_files, target)`: prompt with the facts block;
  validate with `allowed` = every linked file (not just rows shown); then `assemble_page(body, render_relationships(fl))`.
- `assemble_page(body, section)` (pure): silently cut any LLM-written `## Relationships` (to next `## ` or end), append the rendered one.
- New `_refresh_relationships(out_dir, pages, links) -> int`: for every page not regenerated this run,
  re-render the section, write only if changed, don't touch `generated_at`. Plan run: count only.
- Delete `_MAX_NEIGHBORS_IN_PROMPT`. Add `relinked` to `PageCounts.render()`.
- Section 1 hashes `render_graph_context(links[rel])` (frontmatter key `graph_context`).
  With self-refreshing sections, the 2-hop expansion in `_select_targets` is no longer needed.

**Step 4 — `scripts/repo/validate.py`**
- `_REQUIRED_SECTIONS = ("Purpose", "Key elements")`.
- Replace `check_relationships` with `check_unlisted_files(text, rel_path, content, allowed, known)`:
  flag a path-shaped mention in ANY section only when it resolves to a real graph file (path or basename),
  is not in `allowed`, is not the file itself, and does not appear literally in the content.
  Suggest the closest name in `allowed`.
- `validate_page(text, rel_path, content, allowed, known)`.
- Keep `CheckKind.RELATIONSHIP`; message: "`x` is a repo file this file has no graph link to."
- No longer checked: Relationships present / non-empty / paths are neighbours (correct by construction).

**Step 5 — `scripts/repo/modules.py`**
- Import `is_test_path` from the new module.
- `_member_digest`: hash the `purposes` (all the module prompt reads), not full page text —
  otherwise every section refresh triggers module LLM calls.

**Step 6 — docs**: `docs/2brain.md` (check table, page description), `docs/2brain-internals.md` §3 (LLM-written vs graph-rendered, hash contract), `docs/tour.md`, `docs/after-use.md`.

### Tests

`tests/test_file_links.py`:
- Filter: drops the semantic-origin edge (`repo.py → docs/graph-map.md`), `uses` 0.5, `AMBIGUOUS`, same-file; keeps `calls` 0.8.
- No `_origin` anywhere → `file_type` fallback.
- Direction: A imports B → `A.uses ∋ B`, `B.used_by ∋ A`.
- Symbols: `imports_from` adds none; `calls`/`references` add target label; leading `.` stripped.
- Test importer → `tested_by`, not `used_by`; a test file's own page has normal Uses rows.
- Ranking: corroborated before inferred-only; more symbols first; path tie-break.
- Caps: 212 importers → 10 rows + `… and 202 more` + most-used line.
- Determinism: seeded shuffle of nodes/edges → both strings byte-identical.
- Hashed-block stability: shifted `source_location` → same; 7th importer inside `6–20` → same; new semantic node → same.
- Hashed block never contains inbound file names.

`tests/test_validate.py`: linked file passes; unlinked graph file not in content flagged with suggestion;
path quoted in content passes; non-graph path (`graph.json`) passes; missing Relationships is no longer a problem.

`tests/test_generate_layers.py` (FakeLlm): prompt carries the facts block and no Relationships instruction;
page ends with the generated section; an LLM-written Relationships is replaced;
a FRESH page gets its section refreshed after a graph change with **zero** prompts.

`graph_data` parse tests: defaults for `confidence`, `score`, `origin`.

### Verification

- `make check`.
- `2brain wiki . scripts/repo/graph_query.py scripts/repo/graph_data.py` → sections match the examples.
- `2brain wiki .` twice → second run 0 LLM calls; `git diff --stat .2brain/llm-wiki` empty.
- `2brain graph .` twice (semantic pass changes), then `2brain wiki . --plan` → `0 would regenerate`.
- Spot audit: 20 random pages, `grep` every Used by row for the import → 0 false rows.
- Biggest-fan-in page stays within caps (≤ ~35 section lines).
- After section 1: `graph_query.py` page shows the `layers.py` and test rows.

### Risks

- Graph gaps become visible gaps. Wording "none found in the graph" is honest — never "unused". Real fix: section 1.
- Name-resolved INFERRED calls can hit homonyms (two `run()`s) → `(inferred)` tag, ranked last.
- `_origin` is graphify 0.9.13 behaviour. A pin bump must re-check the filter; `file_type` fallback covers graphs without it.
- Hubs still regenerate when a fan-in bucket boundary is crossed or the top-5 symbol set changes. Rare, tied to a real API change.
- Skipping Step 5 → page text changes cascade into module LLM calls.
- Index rebuilds when sections refresh (cheap, stdlib TF-IDF).
- Small models may still write a Relationships section — stripped by code at no cost.

---

## 3. Large files: no more silent truncation

### Root cause

- `_MAX_FILE_CHARS = 12000` (`llm_wiki.py:57`); `_read_truncated` (`:295`) keeps the first 12,000 chars + `... [truncated]`.
- That one string feeds: the page prompt (`_generate_page`), validation (`validate_page`, both calls), prose in `read_pages`.
- Fixed number, unrelated to the window: 12k chars ≈ 3.1k tokens of a 32k window (~10%).
- Nothing tells the model or the reader the file was cut → the page looks complete but describes the start only.
- Evidence: `llm_wiki.py` = 852 lines, 34.3k chars, 44 top-level defs, 12 inside the first 12k. `generate()` (L723) never seen.
- `read_pages` truncation is also a bug: an edit past 12k in a README doesn't change `_member_digest` → the module note stays stale.
- `modules.py`, `index.py`: no truncation of this kind (`index.py`'s `_MAX_CHUNK_CHARS` is unrelated).

### Measurements (2026-11-14, 3 calls)

Setup: RTX 4090 24 GB, Ollama 0.34.0, `qwen3.8:27b` Q4_K_M, `OLLAMA_NUM_CTX=32000`.

| Measure | Value |
|---|---|
| Prefill, 3.3k-token prompt | 1.80 s |
| Prefill, 15k-token prompt | 7.23 s |
| Prefill scaling | linear, ~0.5 s per 1k tokens |
| Decode | ~70 tok/s |
| Chars per token (Python) | 3.85–3.94 |
| Model resident at 32k ctx | 18.19 GB, 16.59 GB on GPU → ~1.6 GB already spills to CPU |
| Wiki call thinks? | **yes** — response has a `thinking` field; `eval_count` includes it |

- A median 18 s page ≈ 1.7 s prefill + ~16 s decode. **Decode is ~90% of the cost.**
- KV cache is allocated for the whole `num_ctx` at load → longer prompts cost prefill time, not VRAM.
- Raising `OLLAMA_NUM_CTX` would spill more to CPU. Budget inside the window; don't grow it.

File sizes here (80 non-prose files): p50 6.4k · p90 17.5k · max 34.4k chars; 14 files > 12k; 0 > 40k.
Sending all 14 whole adds ~31k prompt tokens ≈ 16 s prefill for the entire run.

### Options compared

| Option | What | Pros | Cons | Cost on local 27B |
|---|---|---|---|---|
| **(a) budget from window** | cap = num_ctx − reserves | file shown exactly; one path; no parser | a file over budget still needs a fallback | +~2.8 s for a 34k file; +2–4% run time; VRAM +0 |
| **(b) outline + excerpts** | every top-level declaration (signature + first doc line), then as much body as fits | nothing invisible at any size | needs a declaration finder per language family | same prefill as (a) |
| (c) map-reduce | sections → summaries → page | any size, full detail | k+1 calls; summaries lose exact names; new hallucination point | ~2× on big files; repo-wide ≈ +25% (~+5 h) |
| (d) compaction | strip blanks/comments/imports | free | ~0 gain; comments = 36% of `llm_wiki.py` and carry the "why" | ~0 or harmful |
| (e1) outline from graph.json | labels + `source_location` | precomputed | **stale**: wrong lines, 4 functions that no longer exist (same trap that removed `signature.py`) | — |
| (e2) tree-sitter outline | exact spans, 25 grammars | exact, generic | no Vue grammar; not in host test venv | — |
| (e3) central-first excerpts | most-referenced symbols get bodies | better budget use | couples to graph freshness | — |

### Recommendation: (a) normally, (b) only above the budget — both read the file itself, never the graph

1. Content budget comes from the window. With 32000 → **~73k chars → every file in this repo goes in whole.**
2. A file over budget gets an **outline view**:
   - outline: every top-level declaration with line number, signature, first doc line;
   - excerpts by "water-filling": every declaration gets its first N lines, N as large as fits;
   - hidden code → `... [lines 740-806 not shown]`.
3. Finding declarations:
   - `.py`: stdlib `ast` (handles multi-line string constants like `_PAGE_PROMPT`).
   - Everything else: indentation heuristic — outermost-indent non-closing lines start a declaration;
     comments / JSDoc / decorators attach downward;
     "descend into the owner": one span > 50% of the file → its children become top level
     (Java/C# class, Vue `<script>`, `defineComponent({...})`, `describe(...)`).
   - Wrong spans only move cut points. The view is always real lines, in order, with honest markers.
   - Tree-sitter (e2) can replace the heuristic later behind the same function.
4. Validation checks against **what the model saw** (the view).
5. Every page says which view it came from:
   - frontmatter `view: full` or `view: outline (410 of 852 lines shown)`;
   - outline pages also get a code-inserted note under the title (index and module tier strip frontmatter):
     `> Written from an outline: the model saw every declaration but only 410 of 852 lines. Read the source for details.`
6. `read_pages` reads prose whole → fixes the digest bug, deletes `_read_truncated`.

Not now: (c) map-reduce (doubles decode, the cost that matters — keep as escalation); (d) compaction.

### Budget formula

`view_chars = (window − PROMPT_RESERVE − OUTPUT_RESERVE − ECHO_RESERVE − PROBLEMS_RESERVE) × CHARS_PER_TOKEN`

| Name | Value | Why |
|---|---|---|
| window | `OLLAMA_NUM_CTX` (32000) | the server's real window |
| PROMPT_RESERVE | 1024 tok | template + neighbours + outline instructions ≈ 500, doubled |
| OUTPUT_RESERVE | 4096 tok | thinking + page; same as `_MAX_TOKENS` |
| ECHO_RESERVE | 2048 tok | correction round re-sends the previous answer |
| PROBLEMS_RESERVE | 512 tok | problem list in the correction prompt |
| CHARS_PER_TOKEN | 3.0 | measured 3.85–3.94; slack for TS, minified, non-ASCII |

- 32000 → (32000 − 7680) × 3.0 ≈ **73k chars**. Floor: 8k chars.
- Cloud / CLI providers (no known window): fixed ceiling **96 KB UTF-8**.
  `claude -p` / `copilot -p` pass the prompt as one argv string; Linux caps one argument at 128 KiB (`MAX_ARG_STRLEN`).
  The correction prompt (prompt + answer) must fit too. Also bounds billing.
- Fallback trap: a missing cloud credential silently falls back to Ollama → a 96k prompt would overflow 32k.
  Budget for the fallback target whenever `credential_problem(provider)` is set.

### What the model sees for `scripts/repo/llm_wiki.py`

Default `.env` (32000): **the whole file, verbatim, no marker.**

Outline mode (e.g. `OLLAMA_NUM_CTX=16384`, budget ≈ 26k chars), abbreviated:

```
File content — OUTLINE VIEW: the file has 852 lines; 410 are shown.
Lines "... [lines X-Y not shown]" mark code you did not see. Do not guess it.

Outline (44 top-level declarations):
L43   _LLM_WIKI_SUBPATH = Path(config.LLM_WIKI_DIR)
L69   _PAGE_PROMPT = """You are writing one page of a living wiki that documents a codebase…
L111  def llm_wiki_dir(repo_path: str) -> Path — Return the llm-wiki output directory for a repository.
…
L723  def generate(repo_path, target, *, changed_files, force_all=False, plan_only=False, scope=None) -> WikiSummary — Generate/update the wiki incrementally and return a summary.
L809  def read_pages(repo_path: str, candidates: list[str]) -> dict[str, str] — Read what documents each candidate file, keyed by source path.

Excerpts:
…
def generate(
    repo_path: str,
    target: LlmTarget,
…
... [lines 740-806 not shown]
```

- Multi-line signatures joined on one outline line.
- Every line capped at 400 chars (`…[+N chars]`) → a minified one-liner can't blow the budget.
- Outline capped at 40% of the budget, then `+N more declarations`.

### Implementation

1. **Shared window lookup** (`shared/providers.py`, `repo/arch.py`):
   `context_window(provider) -> int | None` (`OLLAMA_NUM_CTX` for ollama, else `None`);
   `arch._context_window` keeps its `REPO_ARCH_CONTEXT_TOKENS` override, then calls it;
   `_MAX_TOKENS` → public `MAX_OUTPUT_TOKENS`.
2. **New pure `scripts/repo/file_view.py`** (no I/O):
   - `Span` (frozen): `start`, `decl`, `end`, `signature`, `doc`.
   - `FileView` (frozen): `text`, `shown_lines`, `total_lines`, `is_whole`, `label()`.
   - `top_level_spans(rel_path, text)` → `_python_spans` (ast; `SyntaxError` → generic) or `_generic_spans`.
   - `_generic_spans`: outermost-indent rule, comment attachment, owner-descend (≤ 2 levels).
   - `_outline_lines`, `_fill_depth` (binary search for largest N), `_render_excerpts`.
   - `build_view(rel_path, text, budget_chars) -> FileView`.
3. **Budget** in `llm_wiki.py`: `_content_budget(target)` (formula, floor, ceiling, fallback trap).
   Delete `_MAX_FILE_CHARS`, `_read_truncated`.
4. **Prompt**: `_PAGE_PROMPT` gets `{content_note}` (empty in whole mode, "OUTLINE VIEW … do not guess" otherwise).
   Rule for all modes: "In Key elements, cover the public / exported entry points first."
5. **`_generate_page`**: full text → `build_view(...)`; `view.text` in the prompt and both `validate_page` calls; `PageResult.view`.
6. **Provenance**: `"view"` in `_FRONTMATTER_KEYS`; `_write_page` stamps `view.label()`;
   `_with_view_note(body, view)` inserts the blockquote after `# title` (outline pages, after validation).
7. **`read_pages`**: prose read whole; fix its docstring.
8. **Tripwire** (`_call_ollama`): warn when `prompt_eval_count + eval_count >= OLLAMA_NUM_CTX`
   (Ollama dropped the start of the prompt), or `done_reason == "length"`.
9. **Docs**: `docs/2brain-internals.md` — "what the model sees" (budget, view modes, `view:` key); remove the old fixed cap.

### Rollout

- Staleness stays sha256-only (+ section 1's graph-context key). `view` doesn't trigger rebuilds.
- Changing `OLLAMA_NUM_CTX` later → `--force-all`, or delete the affected pages (missing pages always regenerate).
- Existing pages carry the removed `signature:` key → they regenerate on the next run anyway. Adding `view` in the same batch is free.

### Tests

- `tests/test_file_view.py` (new):
  - under budget → `is_whole`, identical text;
  - over budget → every top-level name present, `len(view.text) <= budget`, non-marker lines verbatim and in order, exact marker ranges;
  - Python: column-0 multi-line string makes no fake declarations; decorators + comment block attach; syntax error → generic path;
  - TS: `export function` / `const` / `class` / `interface` / `type`; JSDoc attached; `}` never a declaration;
  - Vue SFC: `<template>` / `<script setup>` / `<style>`; script declarations via descend;
  - single-class Java-like file → methods become top level;
  - 5,000 one-line declarations → outline capped `+N more`, within budget;
  - one 200k-char minified line → line cap holds;
  - monotonic: bigger budget never shows fewer lines.
- Budget tests: 32000 → expected number; tiny window → floor; cloud → ceiling (+ template < 128 KiB); missing credential → local budget.
- `tests/test_generate_layers.py`: small budget → prompt has outline + marker; `view: outline (…)`; note after title;
  a symbol only in hidden lines is flagged by SYMBOL; small file → `view: full`, no note.
- `read_pages`: 20k-char prose returned whole; edit at char 15k changes `_member_digest`.
- `tests/test_arch.py`: update the `OLLAMA_NUM_CTX` monkeypatch target.

### Verification

1. `make check`.
2. `2brain wiki .` → `llm_wiki.py.md` mentions `generate`; `grep -h '^view:' -r .2brain/llm-wiki` → only `view: full`.
3. `OLLAMA_NUM_CTX=16384` run on `scripts/repo/llm_wiki.py` → note present, `view: outline (…)`, no SYMBOL flags for hidden names.
4. Per-page time for the 14 big files before/after: expect +1.5–3 s each.
5. One-off coverage metric: share of public top-level names each big-file page mentions, before vs after.

### Risks

- Chars/token is an estimate (CJK, minified ≈ 1–2). Overflow → Ollama silently drops the prompt START (the instructions).
  Mitigated by 3.0 chars/token, 30%+ reserves, and the step 8 tripwire.
- A long think + page can exceed the 4096 output reserve → tripwire (`done_reason: "length"`).
- "Lost in the middle" on a Q4 27B over ~18k tokens → the coverage metric measures it.
- Heuristic mis-splits move cut points; no text is ever invented.
- Cloud cost: prompts up to ~25k tokens on paid presets (bounded by 96 KB).
- Excluding generated/minified files is `.2brainignore`'s job (section 4), not this view's.

---

## 4. Scope: sensible defaults instead of a blank prompt

### Problem

- First run asks two open questions: "include paths?", "exclude paths?".
- You have to type gitignore globs from memory, for a repo you may not know yet.
- Non-interactive first run documents everything.
- On a big repo that means tests, generated code, fixtures, lockfiles … all get a 18 s LLM page.

### Recommendation

Replace the two prompts with **detect → show the cost → one keypress**.

1. A built-in catalogue of classic "not worth a page" patterns, grouped by category.
2. On first run, count how many documentable files each category matches.
3. Show only the categories that match something, with file count and time saved:

   ```
   Scope    : these look like files not worth a wiki page
     1  tests            1,240 files   ~6 h 12 m
     2  generated/build    310 files   ~1 h 33 m
     3  test fixtures      205 files   ~1 h 02 m
     4  migrations          88 files      ~26 m
     5  type declarations   41 files      ~12 m
   Enter = skip all · numbers = KEEP those (e.g. "4") · e = edit the file after
   ```

4. Write the accepted categories into `.2brainignore`, inside a managed block.
5. Your own patterns live below the block and are never touched.

Time saved uses the recorded wiki rate (new: store `seconds_per_page` in state, like arch does),
falling back to 18 s/page.

### The file it writes

```
[exclude]
# 2brain:defaults start — delete a category to document it again (2brain . --rescope to re-ask)
# tests (1,240 files)
**/tests/**
**/__tests__/**
**/*.test.*
**/*.spec.*
# generated/build (310 files)
dist/**
...
# 2brain:defaults end

# your own patterns
docs/plans/**
!src/legacy/important.spec.ts
```

- Re-include one file with `!path` below the block (gitignore negation; `pathspec` already supports it).
- `--rescope` re-runs the table with the current choices pre-selected.

### Default catalogue (start set)

| Category | Patterns |
|---|---|
| tests | `**/test/**` `**/tests/**` `**/__tests__/**` `**/*.test.*` `**/*.spec.*` `**/test_*.py` `**/*_test.py` `**/*_test.go` `**/conftest.py` `**/e2e/**` `**/cypress/**` `**/playwright/**` |
| test fixtures | `**/fixtures/**` `**/__fixtures__/**` `**/__snapshots__/**` `**/__mocks__/**` `**/testdata/**` |
| generated/build | `dist/**` `build/**` `out/**` `.next/**` `.nuxt/**` `.output/**` `coverage/**` `**/generated/**` `**/__generated__/**` `**/*.generated.*` `**/*.gen.*` `**/*_pb2.py` `**/*.pb.go` |
| vendored | `vendor/**` `third_party/**` `**/node_modules/**` |
| minified/bundles | `**/*.min.js` `**/*.min.css` `**/*.map` `**/*.bundle.js` |
| lockfiles | `**/package-lock.json` `**/yarn.lock` `**/pnpm-lock.yaml` `**/poetry.lock` `**/Cargo.lock` `**/composer.lock` `**/go.sum` |
| type declarations | `**/*.d.ts` |
| migrations | `**/migrations/**` `**/alembic/versions/**` `**/db/migrate/**` |
| stories | `**/*.stories.*` `**/.storybook/**` |
| locale/data | `**/locales/**` `**/i18n/**/*.json` `**/lang/**/*.json` |

Why excluding tests is safe:
- Scope is a documentation filter only. graphify still extracts tests.
- So a page can still say "tested by `tests/test_x.py`" (see section 2).

### Behaviour changes

- Non-interactive first run: apply ALL matching defaults, write the file, print one line:
  `Scope    : 1,884 files skipped by defaults — see .2brainignore (2brain . --rescope to review)`.
  Replaces today's "document everything, write nothing".
- `2brain wiki . --plan` also prints the per-category counts.
- The two free-text prompts in `scope.resolve` are removed (replace, don't shim).
  `--include` / `--exclude` flags and `REPO_INCLUDE` / `REPO_EXCLUDE` stay as they are.

### Implementation

- New `scripts/repo/scope_defaults.py` — pure data: ordered `{category: patterns}`, plus
  `count_matches(files, catalogue) -> {category: count}`.
- `scripts/repo/scope.py`:
  - `_prompt_categories(counts, rate)` → set of accepted categories.
  - `render` / `load` understand the managed block (reuse the start/end-marker helper style from `injection.py`).
  - `resolve()` first-run branch uses the table; non-interactive branch applies all.
- `scripts/repo/state.py` / `llm_wiki.py`: record `seconds_per_page` after a wiki run.

### Tests

- `count_matches` on a fixed file list → expected counts; a category with 0 matches is hidden.
- Keypress parsing: Enter, `"2 4"`, `e`, garbage → re-ask.
- Round trip: write file with block + user lines → load → same `Scope`; user lines untouched on rewrite.
- `!negation` below the block re-includes one file.
- Non-interactive first run writes the file with every matching category.

---

## 5. LLM calls: retry, then move on with a log

### Problem

- `_call_ollama` catches only `ConnectionError` and `HTTPError`.
- A `requests.Timeout` is not caught at all → raw traceback, run dies.
- No retry anywhere. One Ollama hiccup (model reload, OOM on a huge prompt) at hour 3 ends the run.
- When it dies overnight, modules / arch / index / map never run.

### Design

Where: one retry wrapper in `shared/providers.py` around the adapter call, so every
provider (ollama, openai, anthropic, claude-code, copilot-cli) gets it.

Error classes (adapters raise these instead of a bare `LlmError`):

| Kind | Examples | Retried? |
|---|---|---|
| transient | connection refused/reset, HTTP 429 / 5xx, CLI non-zero exit | yes, up to 5 retries |
| timeout | `requests.Timeout`, CLI `TimeoutExpired` | yes, **1 retry only** (decision 1) |
| permanent | HTTP 4xx (not 429), model not found, CLI missing | no — fail fast, stop the run |
| missing credential | existing `MissingCredential` | unchanged (local fallback) |

- Retries: up to **5**, backoff 10 s → 30 s → 60 s → 120 s → 240 s (≈ 7.5 min total).
  Long enough for Ollama to reload a model or recover from OOM.
- Each retry prints one line: `LLM      : retry 2/5 in 30 s — Ollama HTTP 500`.
- After the 5th retry fails: raise `LlmGaveUp(target, attempts, last_error)`.

The page loops catch `LlmGaveUp` and move on:
- `llm_wiki._write_pages`: log the file, skip it, continue.
- Correction round failing: keep the uncorrected page, log "correction skipped".
- `modules.py` per-module loop and the OVERVIEW call: same pattern.
- A skipped page has no file on disk → it is "missing" → the next run picks it up automatically.

### The log

- `.2brain/llm-failures.log`, overwritten at the start of each run (so it describes the last run only).
- Only items that gave up after 5 retries. One line each:
  `2026-11-14T03:12:09Z  wiki  src/foo/bar.ts  6 attempts  last: Ollama HTTP 500`
- Added to the managed `.gitignore` block.
- End of run, when not empty:
  `LLM      : 3 pages skipped after 5 retries — see .2brain/llm-failures.log; re-run 2brain wiki . to retry them`

### Decisions (2026-11-14)

1. **Timeouts get 1 retry; other transient errors get 5.**
   - One timeout = 600 s, so 5 retries would be up to 1 h on ONE page.
   - A timeout is usually the prompt itself (too big/slow), so retrying rarely helps.
   - CodeBoarding's own note says the same: "one generous attempt beats five short ones".
   - A page that gives up on a timeout is logged like any other (`last: timeout after 600 s`).
2. **Circuit breaker: 5 pages in a row giving up → stop the run** with a clear message.
   - Shouldn't happen in practice; it's a guard for "Ollama is really down".
   - Without it, "retry then move on" burns ~7.5 min per page across thousands of pages, logging every one.
   - Any success resets the counter.
   - The stop message names the log and says a re-run resumes where it stopped.

### Tests

- Fake adapter failing N times transiently → succeeds on attempt N+1, N ≤ 5.
- Fails 6 times → `LlmGaveUp`; the wiki loop logs it and writes the other pages.
- Permanent error → no retry, run stops.
- Timeout: fails twice → `LlmGaveUp` after 1 retry (not 5).
- Breaker: 5 consecutive give-ups → run stops; 4 then a success → counter resets, run continues.
- Backoff uses an injected `sleep` so tests take no time.
- Log overwritten per run; line format as above.

Out of scope: graphify and CodeBoarding make their own LLM calls with their own retry logic.

---

## 6. Importance ranking: most-important-first, everywhere

### Root cause

- Nothing knows which files matter more than others.
- So every place that picks or orders files falls back to `sorted(...)`, which is alphabetical.
- Invisible on 92 files. On 3,000 files every cap keeps the `a…` files.

| Where | Today |
|---|---|
| `llm_wiki._plan_pages` (`sorted(targets)`) | Generation order alphabetical → a run stopped at hour 6 has `a…m` only. |
| `llm_wiki._generate_overview` | First 60 files alphabetically + top-10 hubs by raw degree. |
| `modules._module_prompt` (`members[:40]`) | A module note sees its first 40 members alphabetically. |
| `modules._stale_modules` | Module notes generated alphabetically. |
| `modules._mermaid_local` (`sorted(candidates)[:15]`), `_wikilinks` | First 15 linked modules alphabetically; rest silently dropped. |
| `graph_map._file_edges` (`sorted(seen)[:500]`) | Map keeps the 500 alphabetically-first edges. |
| `graph_query._boundary_edges` | 25 rows in edge order, no dedupe: `Graph` appears 12 times in 18 `references` rows. |
| `graph_query.resolve` / `show` members (`[:_MAX_ROWS]`) | Insertion-order cut, nothing says how many were dropped. |
| `llm_wiki._generate_page` (`sorted(neighbors)[:15]`) | Owned by section 2; uses this ranking as a tie-break. |

Checked and left alone: `execution.py` (migrations are time-ordered), `state.py` preview,
`injection.py` god nodes (graphify's own ranking), `modules._mermaid_overview` (already degree-ranked).

### What the graph contains (this repo)

- 2,437 nodes, 3,982 edges, 92 files.
- 54 nodes are external symbols with no `source_file` (`Path`, `BaseMessage`…); `node_path` falls back to their id, so they pass as fake "files".
- Cross-file edges: `calls` INFERRED 247 · `uses` INFERRED 154 · `imports_from` EXTRACTED 129 · `references` EXTRACTED 128 · `calls` EXTRACTED 14 · `indirect_call` INFERRED 9.
- `contains`, `method`, `defines`, `rationale_for` never cross files.
- Ground truth (`ast` over every `.py`): 189 internal import edges; the graph has 129.
- ~24 of the 129 are misresolved: `from repo import X` points at `scripts/repo.py`, not `scripts/repo/X.py`
  (feeds section 1). That's why `scripts/repo.py` tops every in-degree score today, for the wrong reason.

### Candidate scores (real top 15)

`r/` = `scripts/repo/`, `sh/` = `scripts/shared/`. "Fixed graph" = `imports_from` replaced by the AST imports.

| Score | Top 15 (abridged) | Verdict |
|---|---|---|
| A. raw edge count | llm_wiki, modules, repo.py, execution, **4 test files**, … | measures size, not importance — reject |
| B. distinct-file degree (`_file_degrees`) | repo.py, sh/utils, sh/providers, r/commands, r/llm_wiki, r/layers, … | sensible; blind to direction |
| C. import in-degree | repo.py (misresolved), sh/utils, sh/providers, r/graph_data, … | misses commands/llm_wiki; entry points score 0 |
| F. forward PageRank (aider-style) | sh/utils, repo.py, sh/providers, sh/config, … | amplifies the misresolved hub |
| R. reversed PageRank | repo.py, README, docs/…, r/commands | finds orchestrators, also docs — half an answer |
| **G2. two-way PageRank** | repo.py, sh/utils, r/commands, sh/providers, sh/config, r/llm_wiki, r/map_command, r/graph_data, r/layers, r/vault, main, … | **recommended** |

G2 on the fixed graph: repo.py, sh/utils, sh/config, sh/providers, r/commands, r/layers, r/graph_data, main, r/llm_wiki, docker-compose.yml, r/git, r/map_command, …

Community-normalised variants: rejected (a tiny cluster's top file would outrank real hubs).

Robustness to missing imports (measured):

| Score | Top-15 overlap, current vs fixed graph | Mean overlap after dropping 45% of true imports (20 seeds) |
|---|---|---|
| B | 13/15 | 12.65 (min 11) |
| C | 9/15 | — |
| F | 8/15 | — |
| **G2** | 12/15 | **14.05 (min 13)** |

- G2 holds up because `calls`/`references` carry overlapping evidence, and the orchestrator half doesn't need anyone to import the file.

Cost (pure Python, synthetic 3,000 files / 100k file edges): B 0.59 s · G2 0.77 s.

### Recommendation: G2 (two-way PageRank)

- Forward PageRank (foundations) + reversed PageRank (orchestrators), each divided by its max, summed.
- Tie-break: distinct-file degree, then path.
- **Edges:** cross-file; every relation except the known non-dependency ones
  (`contains`, `method`, `defines`, `rationale_for`, `semantically_similar_to`, empty).
  Exclude-list, so new graphify relation names keep working.
- **Direction:** source depends on target.
- **Weights:** EXTRACTED 1.0, anything else 0.5; multiple edges between two files add up.
- **Universe:** only files the caller passes in → drops externals, scoped-out and vendored files.
- **Tests:** never vote (outgoing edges dropped) and sort after every non-test file.
  Otherwise test imports make every tested file look like a hub. Same score whether section 4 scopes tests out or not.
- **No edges at all:** everything ties → path order (today's behaviour, never worse).
- Simpler alternative: B alone (~15 fewer lines, nearly the same top 15 here, less robust, no foundation/orchestrator split).

### Helper design — new `scripts/repo/graph_rank.py`

Stdlib only, imports only `repo.graph_data`, pure (host-safe).

```python
@dataclass(frozen=True)
class Selection(Generic[T]):
    shown: tuple[T, ...]
    omitted: int

@dataclass(frozen=True)
class Ranking:
    order: tuple[str, ...]          # every ranked path, best first
    scores: Mapping[str, float]     # 0..2
    def position(self, path: str) -> int                 # len(order) when unknown
    def sort(self, paths: Iterable[str]) -> list[str]     # by position, then path
    def top(self, paths: Iterable[str], limit: int) -> Selection[str]

def take(items: Sequence[T], limit: int) -> Selection[T]
def omitted_line(count: int, noun: str) -> str   # "… and 72 more files (lowest-ranked omitted)"; "" for 0
def file_dependencies(graph: Graph, universe: AbstractSet[str]) -> dict[str, dict[str, float]]
def pagerank(edges: Mapping[str, Mapping[str, float]], nodes: Sequence[str]) -> dict[str, float]
def rank_files(graph: Graph | None, universe: Iterable[str] | None = None) -> Ranking
```

- `pagerank`: damping 0.85, ≤ 50 iterations, stop at Δ < 1e-9; dangling files share their mass evenly.
- `file_dependencies` keeps test edges (section 2 needs "tested by"); only `rank_files` drops tests as voters.
- Ordering key everywhere: `(is_test, -score, -distinct_degree, path)`.

`scripts/repo/graph_data.py`:
- `GraphEdge.confidence`, `GraphNode.external` (True when the path came only from the id fallback).
- `file_neighbours(graph) -> dict[str, set[str]]` — undirected, distinct files, no self-links, externals skipped.
  Replaces `graph_query._file_degrees` and `llm_wiki._build_adjacency` (same logic written twice today).

Section 2 uses `Ranking.position(path)` as its global tie-break.

### Per-call-site changes

**Wiki order (`llm_wiki`)**
- `generate` loads the typed graph once (`load_model`); delete `_read_nodes`, `_build_adjacency`.
- `ranking = rank_files(graph, universe=candidates)`; add to `WikiSummary`.
- `_plan_pages` iterates `ranking.sort(targets)`.
- Missing and stale pages mixed in pure rank order (a stale central page beats a missing leaf).
- **Resume needs no new state:** each run rebuilds `pending` from disk and re-ranks it.
- One header line: `LLM Wiki : 2,950 pages to write, most central first (1st: scripts/repo.py)`.
- `--plan` prints in the same order → previews what a partial run would finish.
- Remove `_generate_overview`, `_write_overview`, `_OVERVIEW_PROMPT`, `_MAX_OVERVIEW_FILES` (OVERVIEW moves, below).
- OVERVIEW filename → `shared/config.py` `LLM_WIKI_OVERVIEW` (`injection.py`, `html_view.py` hard-code it today).

**Module prompt (`modules._module_prompt`)**
- `sel = tier.ranking.top(members, _MAX_FILES_IN_PROMPT)`.
- Header: `Files in this module, most central first (40 of 112 shown):` + `omitted_line(...)`.
- Prompt rule: "Files are listed most central first; use that when choosing Key parts and Where to start."
- `_member_digest` stays over sorted members → a ranking shift alone does not regenerate a note.

**Module order and links (`modules.py`)**
- `module_importance(grouped, ranking)` = sum of member scores; `rank_modules` by `(-mass, module)`.
- `_stale_modules`, `_write_notes` links, `_wikilinks` (`… and N more (lowest-ranked)`) in that order.
- `_mermaid_local`: top 15 by importance + `_N more connected modules not drawn (lowest-ranked)._`
- `ModuleSummary.briefs` (module, title, file count, purpose line, linked modules) for OVERVIEW.

**OVERVIEW — new `scripts/repo/overview.py`, built from the module tier**
- Evidence: the module note `knowledge-hub_scripts.md` correctly separates `brain/` from `repo/`; the file-list OVERVIEW mixed them.
- Pipeline (`commands.run_wiki`): wiki pages → module tier → **overview** (today OVERVIEW runs before modules exist).
- Prompt inputs:
  - every module by importance: title, file count, purpose line, linked modules;
  - "top 15 of N files by centrality": purpose line + `imports N files · imported by M files`
    (lets the model tell entry points like `repo.py`, imported by 0, from foundations).
- Freshness: frontmatter `sha256` = digest of the rendered prompt; regenerate on mismatch, missing file, or `--force-all`.
- `generate(repo_path, target, *, briefs, central, force_all, plan_only) -> tuple[bool, LlmTarget]`.
- Section 5's `LlmGaveUp` handling wraps this call too.

**Map (`graph_map`)**
- `select_call_edges(graph, code_files, ranking) -> Selection[dict]`:
  count call edges per file pair, rank by `(-(score[a]+score[b]), -count, a, b)`, keep top 500,
  emit sorted by `(a, b)` for stable diffs.
- `to_architecture` takes the selected edges (stays pure).
- `map_command` prints `Map      : 500 of 1,234 call edges drawn (lowest-ranked omitted)` when cut. Update `docs/graph-map.md`.

**Structure queries (`graph_query`)**
- `overview`: `hub_files` = top 10 of `rank_files(graph)` with `score` and `connected_files`.
- `show` / `_boundary_edges`: group by other node per relation; row = `node_dict` + `"edges": n`;
  sort `(-edges, ranking.position(path), label, id)`; `take(_MAX_ROWS)`;
  add `"omitted": {"out": {rel: n}, "in": {rel: n}}` for relations that were cut.
- `show` members sorted by label + `members_omitted`; `resolve` candidates ranked + `candidates_omitted`.
- `find`: tie-break `(-score, position, label, id)` (optional).
- Cost: ~+1 s per call on a 50k-node graph. Fallback: rank only when a list overflows.

### Implementation steps

1. `graph_data.py`: `GraphEdge.confidence`, `GraphNode.external`, `file_neighbours()`.
2. `graph_rank.py` (new). Remove `_TEST_DIR_NAMES` copies from `modules.py` / `graph_map.py`.
3. `graph_query.py`: `file_neighbours`, `overview`, `show`, `resolve`, `find`.
4. `llm_wiki.py`: typed graph load, `WikiSummary.ranking`, ranked `_plan_pages`, header line, overview code deleted.
5. `modules.py`: ranking param, `module_importance` / `rank_modules`, prompt selection, ordered links, diagram note, `briefs`.
6. `overview.py` (new), `commands.run_wiki`, `shared/config.py`, `injection.py`, `html_view.py`.
7. `graph_map.py` + `map_command.py`.
8. Docs: `docs/2brain-internals.md` (OVERVIEW from modules, generation order), `docs/graph-map.md`, `structure show` fields.

### Tests

- `tests/test_graph_rank.py` (new):
  - star graph → hub first; pure entry point (imports 5, imported by 0) still top 3;
  - adding `tests/test_x.py → a.py` doesn't change `a.py`'s score; tests sort last;
  - INFERRED weighs half of EXTRACTED; excluded relations and intra-file edges change nothing;
  - externals / out-of-universe paths never ranked; no edges → path order; deterministic;
  - `take` / `top` / `omitted_line` counts; PageRank mass ≈ 1 with dangling files.
- `test_graph_data.py`: `confidence` parsed; `external` only for id-fallback nodes; `file_neighbours` no self-links.
- `test_llm_wiki_graph.py`: plan follows ranking; with 2 of 5 pages written, re-run pending = remaining 3 in rank order; plan run in rank order; overview tests move out.
- `test_modules.py`: 60 members → top 40 + omitted line, lowest-ranked absent; stale modules in importance order; "not drawn" note past 15.
- `test_overview.py` (new): prompt has module purposes and role counts; digest stable / changes with a purpose / skips the call when equal.
- `test_graph_map.py`: 600 candidate edges → top 500 kept, omitted 100, sorted output.
- `test_graph_query.py`: 12 edges to one node → one row `edges: 12`; `omitted` filled; `hub_files` ranked; `candidates_omitted`.
- `test_generate_layers.py`: OVERVIEW.md written after the module notes.

### Verification (this repo)

1. `make check`.
2. `2brain wiki . --plan` starts `scripts/repo.py`, `scripts/shared/utils.py`, `scripts/repo/commands.py` …; tests last.
3. Delete 5 scattered pages, plan → just those 5, in rank order.
4. Kill a wiki run after ~10 pages → the pages on disk are the top 10.
5. `2brain structure . show scripts/repo/graph_query.py` → `Graph` once with `edges: 12`.
6. `2brain structure . overview` → `hub_files` = the G2 top 10.
7. OVERVIEW.md describes `main.py` + `brain/` and `repo.py` + `repo/` as two separate pipelines.
8. `2brain map .` prints `N of M call edges` only if M > 500.
9. After section 1 lands: top 15 still contains the five central files.

### Risks

- Ranking moves after the section 1 fix — expected, nothing is stored.
- Barrel files / generated clients rise to the top (both PageRank halves reward them). Mitigation: section 4 defaults; a barrel page is cheap.
- Small graphs: the bottom of the order is noise (`docker-compose.yml` in the top 15 here). Deterministic; harmless.
- A partial run can leave a peripheral module with no pages (global order).
  Considered: round-robin by module. Not chosen until a real partial run shows empty modules.
- `structure` +~1 s on 50k nodes (fallback above).
- OVERVIEW depends on the module tier; if modules fail, OVERVIEW isn't refreshed. `injection.py` already requires both to exist.

---

## Cross-section decisions (2 ↔ 6)

Both agents planned overlapping helpers. One home each:

- **`is_test_path` / `TEST_DIR_NAMES`** → new tiny `scripts/repo/paths.py`.
  Used by `graph_rank.py` (section 6), `file_links.py` (section 2), `modules.py`, `graph_map.py`. Delete the duplicated `_TEST_DIR_NAMES`.
- **`graph_data.py` additions land once, in Phase 6 step 1:**
  `GraphEdge.confidence` + `score`, `GraphNode.origin` + `file_type` + `external`, `file_neighbours()`.
  Section 2 Step 1 then has nothing left to add.
- **Typed graph load in `llm_wiki.generate`** (`load_model` once) is done in Phase 6;
  section 2 builds `build_file_links(graph, …)` on that same object.
- **Test-file rule must be identical** for "tests never vote" (6) and "Tested by" (2) — guaranteed by the single `is_test_path`.

## Quick fix found on the way (do in Phase 6)

- `path.lstrip("./")` strips CHARACTERS, not a prefix: `.github/workflows/ci.yml` → `github/workflows/ci.yml`.
  - Verified: the wiki has `github/workflows/ci.yml.md` and no `.github/` page.
  - Big-repo impact: every dot-folder (`.github/`, `.storybook/`, `.vitepress/`, `.config/`) is never documented.
  - Sites: `llm_wiki.py:197,212,213`, `graph_data.py:134`, `graph_query.py:66`.
  - Fix: `removeprefix("./")`. Test: `.github/x.yml` and `./src/a.py` both normalise correctly.

---

## 7. Architecture layer (CodeBoarding) on a big repo

### 7a. Leftover pages from older runs (bug)

- CodeBoarding writes pages into `.codeboarding/`. We copy them into `.2brain/arch/`.
- `_mirror_pages` deletes pages in `.2brain/arch/` that are not in `.codeboarding/`.
- But nothing ever cleans `.codeboarding/*.md` itself. A page from an older run stays there and is copied forever.
- Today: 11 pages, but the overview links 5 → two contradictory architectures side by side.
- Fix: delete `.codeboarding/*.md` right before `_render_markdown` (`arch.py`, in `_run_codeboarding`).
  Do not touch `analysis.json` / `fingerprint.json` / `cache/` — they are the incremental baseline.
- Test: old `.md` in a tmp `.codeboarding/`, fake render writes a new set → only the new set ends up in `.2brain/arch/`.

### 7b. Agent timeout

- CodeBoarding runs an AI agent in steps; each step waits for the model at most 300 s (600 s on retry).
- On a big repo with a local 27B model, one step can take longer → step fails → arch fails hours in.
- The override already exists: `REPO_ARCH_AGENT_TIMEOUT` (commented out in `.env-example`).
- CodeBoarding also retries a timed-out step up to 5 times, each restarting the same reasoning from scratch.
  So 5 × 300 s can burn 25 min on one doomed step.
- Change: when the arch preset is a local Ollama model and the variable is unset, default it to 7200 s
  (the value `.env-example` already suggests). Print the value used at the start of the arch run.

### 7c. Language support preflight

- CodeBoarding reads code through language servers (the engines editors use for go-to-definition).
- The image bundles them for Python, TypeScript, JavaScript and PHP only.
- On another language the arch layer fails, or quietly analyses only part of the repo.
- Unknown: whether `.vue` single-file components are understood (needs a check, possibly Volar).
- Change: before the arch run, count source files per language.
  If the main languages have no bundled server, say so and skip arch with a clear message — before spending hours.

---

## Order and commits

Order (each phase independently shippable):

1. Phase 5 — retry + failure log (protects every later run).
2. Phase 7 — arch fixes (small).
3. Phase 4 — scope defaults (cuts the run size).
4. Phase 1a — import edges (§1.1–1.7, 1.9 import tests). Graph only; no wiki change yet.
5. Phase 6 — importance ranking + `graph_data` additions + `paths.py` + the `lstrip` fix (section 2 reuses these).
6. Phase 2 — relationships, together with §1.8 page invalidation (the key hashes section 2's block, so they ship as one).
7. Phase 3 — large-file view.
8. Phase 1b — auto-import edges (§1.7 step 9). Always built (universal); it does nothing on repos without auto-import config.

Each phase that touches `llm_wiki.py` builds on the previous one — don't run them in parallel lanes.

Then, on the big repo, before the full run:

0. **Thinking on/off test (biggest single lever).** Wiki calls think by default (measured in section 3);
   decode is ~90% of page time. Generate the same ~20 pages with `"think": false` and with thinking on.
   Compare time and quality (Purpose correct? Key elements complete? validator flags?).
   If quality holds, the 20 h run could roughly halve. Make it a preset option, not a hardcode.
1. `2brain graph .` only → re-run the import-coverage measurement for its language.
2. `2brain wiki . --plan` → page count, time estimate, per-category scope counts.
3. Pilot: one folder (~100 pages, ~30 min). Compare 10 pages against the source.
4. Full run in separate steps: wiki → modules → arch → map. Not `2brain .` overnight.

## Findings

(Workers: add verified facts and failed assumptions here.)
