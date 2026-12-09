---
tags:
  - 2brain
  - 2brain/arch
  - project/knowledge-hub
type: architecture
component: Context_Index_Injection
---

```mermaid
graph LR
    IDF_Weighted_Retrieval_Layering_Engine["IDF-Weighted Retrieval & Layering Engine"]
    AI_Editor_Context_Injection["AI Editor Context Injection"]
    Index_Construction_Persistence_Graphify_Patch["Index Construction, Persistence & Graphify Patch"]
    IDF_Weighted_Retrieval_Layering_Engine -- "Orchestrates injection as the final output stage, passing index revision for freshness stamping" --> AI_Editor_Context_Injection
    IDF_Weighted_Retrieval_Layering_Engine -- "Drives chunk-corpus construction and memory entry lifecycle (add, sync, report) as part of the index build" --> Index_Construction_Persistence_Graphify_Patch
    AI_Editor_Context_Injection -- "Probes memory content to decide whether to advertise REPO_MEMORY.md in editor routing rules" --> Index_Construction_Persistence_Graphify_Patch
    Index_Construction_Persistence_Graphify_Patch -- "Supplies serialized index and memory data via on-disk files that the retrieval engine reads back for semantic queries" --> IDF_Weighted_Retrieval_Layering_Engine
```

## Details

The context-bridge layer that builds a chunked, IDF-weighted index of repo artifacts, manages memory and layering, and injects AI-ready context into the vault/start page (with a graphify patch applied to support it).

### IDF-Weighted Retrieval & Layering Engine
The core search-and-rank engine. It tokenizes and chunks every indexable artifact (wiki pages, prose sources, memory entries, runtime metadata), computes smoothed IDF weights across the corpus, performs cosine/dot-product similarity scoring, expands user queries with confidence-seeded term expansion, and applies per-source caps and staleness detection to keep results relevant. The layering logic determines which tier of artifact a query should target, and the memory module supplies durable entries that participate in the same vector space. This is the brain of the 2brain query command.

**Related Classes/Methods**:

- `scripts.repo.index._compute_idf`:385-396
- `scripts.repo.index._cosine`:432-436
- `scripts.repo.index._expanded_query`:640-660
- `scripts.repo.index._is_stale_prose_page`:236-250

**Source Files:**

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
  - `scripts.repo.layers.require_pipeline_artifacts` (L38-L44) - Function
  - `scripts.repo.layers._print_build_report` (L47-L61) - Function
  - `scripts.repo.layers._layer_records` (L64-L94) - Function
  - `scripts.repo.layers.build_layers` (L97-L130) - Function
  - `scripts.repo.layers.rebuild_pinned` (L133-L153) - Function
  - `scripts.repo.layers.run_reindex` (L178-L187) - Function
  - `scripts.repo.layers.run_remember` (L190-L208) - Function
- `scripts/repo/memory.py`
  - `scripts.repo.memory.memory_digest` (L184-L188) - Function

### AI Editor Context Injection
The output/injection surface that translates the pipeline's artifacts into editor-specific, AI-consumable context. It probes the repo for which artifacts actually exist and carry content, then emits targeted routing rules (trigger-condition to artifact-path mappings) for Claude, Copilot, and Cursor. It also generates git-hygiene blocks, freshness notes that instruct the assistant to verify artifact currency against a pinned commit, and graph-report highlights that inline the most structurally significant nodes. This is the last mile that makes the vault/start page actionable by an LLM session.

**Related Classes/Methods**:

- `scripts.repo.injection._probe_artifacts`:46-87
- `scripts.repo.injection._routing_rules`:108-150
- `scripts.repo.injection._inject_claude`:464-466
- `scripts.repo.injection._freshness_note`:90-105
- `scripts.repo.injection._graph_report_highlights`:168-202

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

### Index Construction, Persistence & Graphify Patch
The build-and-persist layer that assembles the chunk corpus, writes the index file to disk, and ensures the pinned graphifyy dependency produces a clean graph for the index to consume. It builds chunk records from artifacts (splitting frontmatter to avoid IDF pollution), prose sources, and memory entries; serializes them via append/trailing-block writers into the on-disk index; manages the memory file and its human-readable report; and applies a targeted source patch to graphify/dedup.py so that cross-chunk node ID collisions carry forward metadata fields instead of silently discarding them.

**Related Classes/Methods**:

- `scripts.repo.index._build_chunk_records`:299-382
- `scripts.repo.index._append_block`:154-158
- `scripts.repo.memory._memory_file`:22-24
- `patches.graphify.apply._patch`:120-136
- `scripts.repo.index._title_tokens_source`:286-296

**Source Files:**

- `patches/graphify/apply.py`
  - `patches.graphify.apply._site_packages` (L115-L117) - Function
  - `patches.graphify.apply._patch` (L120-L136) - Function
  - `patches.graphify.apply.main` (L139-L142) - Function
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
