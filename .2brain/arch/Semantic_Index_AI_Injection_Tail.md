---
tags:
  - 2brain
  - 2brain/arch
  - project/knowledge-hub
type: architecture
component: Semantic_Index_AI_Injection_Tail
---

```mermaid
graph LR
    Layer_Tail_Orchestrator_Retrieval_Surface["Layer Tail Orchestrator & Retrieval Surface"]
    AI_Target_Bridge_Canonical_Context_Writer["AI-Target Bridge & Canonical Context Writer"]
    Corpus_Chunking_Durable_Memory_Store["Corpus Chunking & Durable Memory Store"]
    Layer_Tail_Orchestrator_Retrieval_Surface -- "sequences the context-write and AI-injection tail steps" --> AI_Target_Bridge_Canonical_Context_Writer
    Layer_Tail_Orchestrator_Retrieval_Surface -- "drives index build and durable-memory sync/report as the data-preparation substrate" --> Corpus_Chunking_Durable_Memory_Store
    AI_Target_Bridge_Canonical_Context_Writer -- "reads durable memory to decide which artifacts to advertise in the canonical context" --> Corpus_Chunking_Durable_Memory_Store
```

## Details

The shared tail every layer ends with, plus the retrieval surface. build_layers sequences the memory report, semantic index build, memory sync, canonical context write, and AI-target injection, all stamped with the same head. build_index tokenizes artifacts/prose into TF-IDF vectors and persists repo-index.json; injection.py writes the editor bridge files (Claude/Copilot/Cursor) and REPO_CONTEXT.md; memory.py holds durable repository memory. The query command reads this index for semantic retrieval. This is the cross-layer artifact producer and the AI-bridge boundary.

### Layer Tail Orchestrator & Retrieval Surface
The cross-layer entry point that sequences the whole tail and the read-side retrieval surface. `build_layers` (and its `rebuild_pinned`/`rebuild_at_head` wrappers) orders memory-report → index-build → memory-sync → context-write → injection, threading a single `head` through every step and recording per-layer state. The `query` command path (`_cmd_query` → `run_query`) loads `repo-index.json` and performs cosine scoring with confidence-gated query expansion, per-source capping, and top-k ranking. This is the flow spine of the subsystem: it owns the build ordering and the retrieval read path.

**Related Classes/Methods**:

- `scripts.repo.layers.build_layers`:97-130
- `scripts.repo.index.build_index`:456-536
- `scripts.repo._cmd_query`:175-178
- `scripts.repo.index._score_chunks`:602-620
- `scripts.repo.index._expanded_query`:640-660

**Source Files:**

- `scripts/repo.py`
  - `scripts.repo._cmd_query` (L175-L178) - Function
- `scripts/repo/index.py`
  - `scripts.repo.index._index_file` (L109-L111) - Function
  - `scripts.repo.index._stem` (L114-L136) - Function
  - `scripts.repo.index._tokenize` (L139-L141) - Function
  - `scripts.repo.index._hash_text` (L144-L146) - Function
  - `scripts.repo.index._artifact_files` (L212-L233) - Function
  - `scripts.repo.index._is_stale_prose_page` (L236-L250) - Function
  - `scripts.repo.index._compute_idf` (L385-L396) - Function
  - `scripts.repo.index._vectorize` (L402-L422) - Function
  - `scripts.repo.index._dot` (L425-L429) - Function
  - `scripts.repo.index._cosine` (L432-L436) - Function
  - `scripts.repo.index._artifact_digest` (L439-L448) - Function
  - `scripts.repo.index._memory_count` (L451-L453) - Function
  - `scripts.repo.index.build_index` (L456-L536) - Function
  - `scripts.repo.index.load_index` (L539-L550) - Function
  - `scripts.repo.index._cap_per_source` (L553-L577) - Function
  - `scripts.repo.index._confident_seed` (L580-L589) - Function
  - `scripts.repo.index._load_index_parts` (L592-L599) - Function
  - `scripts.repo.index._score_chunks` (L602-L620) - Function
  - `scripts.repo.index._expansion_terms` (L623-L637) - Function
  - `scripts.repo.index._expanded_query` (L640-L660) - Function
  - `scripts.repo.index._shape_results` (L663-L683) - Function
  - `scripts.repo.index.semantic_query` (L686-L703) - Function
- `scripts/repo/layers.py`
  - `scripts.repo.layers._print_build_report` (L47-L61) - Function
  - `scripts.repo.layers._layer_records` (L64-L94) - Function
  - `scripts.repo.layers.build_layers` (L97-L130) - Function
  - `scripts.repo.layers._print_query_match` (L260-L265) - Function
  - `scripts.repo.layers.run_query` (L268-L285) - Function
- `scripts/repo/memory.py`
  - `scripts.repo.memory.memory_digest` (L184-L188) - Function

### AI-Target Bridge & Canonical Context Writer
The AI-bridge boundary. Produces the canonical `REPO_CONTEXT.md` (core artifacts, routing rules, graph highlights, index metadata, query usage) and writes the per-assistant integration files — `CLAUDE.md`, `.github/copilot-instructions.md`, `.cursor/rules/2brain.mdc` — via a target-dispatch table (`_TARGET_WRITERS`), plus repo hygiene files (`.gitignore`, `.gitattributes`, `.graphifyignore`) that are written even for the neutral target. Idempotent via managed-block replace/append. This is the outward-facing surface that makes the generated context consumable by external AI editors.

**Related Classes/Methods**:

- `scripts.repo.injection.inject_for_target`:491-502
- `scripts.repo.injection.write_repo_context`:505-558
- `scripts.repo.injection._inject_claude`:464-466
- `scripts.repo.injection._write_repo_hygiene`:429-461

**Source Files:**

- `scripts/repo/injection.py`
  - `scripts.repo.injection._probe_artifacts` (L46-L87) - Function
  - `scripts.repo.injection._freshness_note` (L90-L105) - Function
  - `scripts.repo.injection._routing_rules` (L108-L150) - Function
  - `scripts.repo.injection._report_section` (L158-L165) - Function
  - `scripts.repo.injection._graph_report_highlights` (L168-L202) - Function
  - `scripts.repo.injection._claude_inline` (L205-L220) - Function
  - `scripts.repo.injection._copilot_inline` (L223-L231) - Function
  - `scripts.repo.injection._cursor_rule` (L234-L250) - Function
  - `scripts.repo.injection._write_if_changed` (L253-L261) - Function
  - `scripts.repo.injection._replace_or_append` (L264-L281) - Function
  - `scripts.repo.injection._git_ignores` (L284-L296) - Function
  - `scripts.repo.injection._graphifyignore_dirs` (L299-L317) - Function
  - `scripts.repo.injection._graphifyignore_block` (L320-L339) - Function
  - `scripts.repo.injection._gitattributes_block` (L342-L355) - Function
  - `scripts.repo.injection._gitignore_block` (L358-L411) - Function
  - `scripts.repo.injection._remove_managed_block` (L414-L426) - Function
  - `scripts.repo.injection._write_repo_hygiene` (L429-L461) - Function
  - `scripts.repo.injection._inject_claude` (L464-L466) - Function
  - `scripts.repo.injection._inject_copilot` (L469-L471) - Function
  - `scripts.repo.injection._inject_cursor` (L474-L476) - Function
  - `scripts.repo.injection._inject_neutral` (L479-L480) - Function
  - `scripts.repo.injection.inject_for_target` (L491-L502) - Function
  - `scripts.repo.injection.write_repo_context` (L505-L558) - Function

### Corpus Chunking & Durable Memory Store
The data-preparation and persistence foundation feeding the index. On the index side it selects in-scope artifacts and prose sources, splits frontmatter, chunks plain text, and derives title tokens (path + first heading) that are weight-boosted into every chunk's vector. On the memory side it owns durable repository memory: load/validate/add entries (dedup by kind+text), persist `repo-memory.json`, mirror `REPO_MEMORY.md`, and compute the memory digest that folds into the index revision. This is the corpus-and-memory substrate the orchestrator (Group 1) builds the index from.

**Related Classes/Methods**:

- `scripts.repo.index._build_chunk_records`:299-382
- `scripts.repo.index._title_tokens_source`:286-296
- `scripts.repo.memory.add_entry`:91-131
- `scripts.repo.memory.load_entries`:40-76
- `scripts.repo.memory._write_entries`:79-88

**Source Files:**

- `scripts/repo/index.py`
  - `scripts.repo.index._load_text` (L149-L151) - Function
  - `scripts.repo.index._append_block` (L154-L158) - Function
  - `scripts.repo.index._append_trailing_block` (L161-L173) - Function
  - `scripts.repo.index._chunk_plain_text` (L176-L209) - Function
  - `scripts.repo.index._title_tokens_source` (L286-L296) - Function
  - `scripts.repo.index._build_chunk_records` (L299-L382) - Function
- `scripts/repo/memory.py`
  - `scripts.repo.memory._memory_file` (L22-L24) - Function
  - `scripts.repo.memory._memory_report_file` (L27-L29) - Function
  - `scripts.repo.memory._normalize_text` (L32-L37) - Function
  - `scripts.repo.memory.load_entries` (L40-L76) - Function
  - `scripts.repo.memory._write_entries` (L79-L88) - Function
  - `scripts.repo.memory.add_entry` (L91-L131) - Function
  - `scripts.repo.memory.sync_entries` (L134-L146) - Function
  - `scripts.repo.memory.write_memory_report` (L149-L181) - Function
