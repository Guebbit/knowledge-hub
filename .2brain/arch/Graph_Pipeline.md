---
tags:
  - 2brain
  - 2brain/arch
  - project/knowledge-hub
type: architecture
component: Graph_Pipeline
---

```mermaid
graph LR
    Semantic_Index_AI_Injection_Tail["Semantic Index & AI-Injection Tail"]
    Command_Dispatch_Pipeline_Orchestration["Command Dispatch & Pipeline Orchestration"]
    Graph_Data_Model_Scope_Signature_Domain["Graph Data Model & Scope/Signature Domain"]
    Semantic_Index_AI_Injection_Tail -- "calls" --> Command_Dispatch_Pipeline_Orchestration
    Semantic_Index_AI_Injection_Tail -- "Consumes scope to select the prose corpus for the semantic index" --> Graph_Data_Model_Scope_Signature_Domain
    Command_Dispatch_Pipeline_Orchestration -- "Drives the shared pipeline tail (graph/reindex/query) and per-layer artifact build" --> Semantic_Index_AI_Injection_Tail
    Command_Dispatch_Pipeline_Orchestration -- "Resolves and describes repository scope before dispatching layers" --> Graph_Data_Model_Scope_Signature_Domain
    Graph_Data_Model_Scope_Signature_Domain -- "Provides graph artifact as index corpus input (file-based data flow)" --> Semantic_Index_AI_Injection_Tail
    click Semantic_Index_AI_Injection_Tail href "./Semantic_Index_AI_Injection_Tail.md" "Details"
    click Command_Dispatch_Pipeline_Orchestration href "./Command_Dispatch_Pipeline_Orchestration.md" "Details"
    click Graph_Data_Model_Scope_Signature_Domain href "./Graph_Data_Model_Scope_Signature_Domain.md" "Details"
```

## Details

The core repository-intelligence pipeline: orchestrates the graph layer (graphify extraction, execution, semantic index, memory, and AI-target injection) and the shared build_layers tail every layer ends with, plus the top-level command dispatch (all, graph, wiki, arch).

### Semantic Index & AI-Injection Tail [[Expand]](./Semantic_Index_AI_Injection_Tail.md)
The shared tail every layer ends with, plus the retrieval surface. build_layers sequences the memory report, semantic index build, memory sync, canonical context write, and AI-target injection, all stamped with the same head. build_index tokenizes artifacts/prose into TF-IDF vectors and persists repo-index.json; injection.py writes the editor bridge files (Claude/Copilot/Cursor) and REPO_CONTEXT.md; memory.py holds durable repository memory. The query command reads this index for semantic retrieval. This is the cross-layer artifact producer and the AI-bridge boundary.

**Related Classes/Methods**:

- `scripts.repo.layers.build_layers`:97-130
- `scripts.repo.index.build_index`:456-536
- `scripts.repo.injection.inject_for_target`:491-502
- `scripts.repo._cmd_query`:175-178

**Source Files:**

- `scripts/repo.py`
  - `scripts.repo._cmd_query` (L175-L178) - Function
- `scripts/repo/index.py`
  - `scripts.repo.index._index_file` (L109-L111) - Function
  - `scripts.repo.index._stem` (L114-L136) - Function
  - `scripts.repo.index._tokenize` (L139-L141) - Function
  - `scripts.repo.index._hash_text` (L144-L146) - Function
  - `scripts.repo.index._load_text` (L149-L151) - Function
  - `scripts.repo.index._append_block` (L154-L158) - Function
  - `scripts.repo.index._append_trailing_block` (L161-L173) - Function
  - `scripts.repo.index._chunk_plain_text` (L176-L209) - Function
  - `scripts.repo.index._artifact_files` (L212-L233) - Function
  - `scripts.repo.index._is_stale_prose_page` (L236-L250) - Function
  - `scripts.repo.index._title_tokens_source` (L286-L296) - Function
  - `scripts.repo.index._build_chunk_records` (L299-L382) - Function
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
- `scripts/repo/layers.py`
  - `scripts.repo.layers._print_build_report` (L47-L61) - Function
  - `scripts.repo.layers._layer_records` (L64-L94) - Function
  - `scripts.repo.layers.build_layers` (L97-L130) - Function
  - `scripts.repo.layers._print_query_match` (L260-L265) - Function
  - `scripts.repo.layers.run_query` (L268-L285) - Function
- `scripts/repo/memory.py`
  - `scripts.repo.memory._memory_file` (L22-L24) - Function
  - `scripts.repo.memory._memory_report_file` (L27-L29) - Function
  - `scripts.repo.memory._normalize_text` (L32-L37) - Function
  - `scripts.repo.memory.load_entries` (L40-L76) - Function
  - `scripts.repo.memory._write_entries` (L79-L88) - Function
  - `scripts.repo.memory.add_entry` (L91-L131) - Function
  - `scripts.repo.memory.sync_entries` (L134-L146) - Function
  - `scripts.repo.memory.write_memory_report` (L149-L181) - Function
  - `scripts.repo.memory.memory_digest` (L184-L188) - Function

### Command Dispatch & Pipeline Orchestration [[Expand]](./Command_Dispatch_Pipeline_Orchestration.md)
The entry point and sequencing logic for the whole pipeline. It parses CLI flags into RunOptions, resolves the LLM preset/target and AI-target, announces the run, and dispatches the all, graph, wiki, arch, reindex, and remember commands. _cmd_all settles each layer's credentials once and drives run_all (graph → wiki → arch), while _cmd_graph drives run_graph. This is the control plane that owns the pipeline order and per-layer target resolution.

**Related Classes/Methods**:

- `scripts.repo._cmd_all`:114-142
- `scripts.repo._cmd_graph`:145-152
- `scripts.repo._run_options`:102-111
- `scripts.repo._target_for`:86-88

**Source Files:**

- `scripts/repo.py`
  - `scripts.repo._target_for` (L86-L88) - Function
  - `scripts.repo._announce_target` (L91-L93) - Function
  - `scripts.repo._announce_run` (L96-L99) - Function
  - `scripts.repo._run_options` (L102-L111) - Function
  - `scripts.repo._cmd_all` (L114-L142) - Function
  - `scripts.repo._cmd_all.settle` (L131-L135) - Function
  - `scripts.repo._cmd_graph` (L145-L152) - Function
  - `scripts.repo._cmd_reindex` (L165-L172) - Function
  - `scripts.repo._cmd_remember` (L191-L198) - Function
  - `scripts.repo._cmd_wiki` (L201-L220) - Function
  - `scripts.repo._cmd_arch` (L223-L232) - Function
- `scripts/repo/arch.py`
  - `scripts.repo.arch.arch_dir` (L138-L140) - Function
  - `scripts.repo.arch._clean_page` (L486-L501) - Function
  - `scripts.repo.arch._page_frontmatter` (L504-L523) - Function
  - `scripts.repo.arch._mirror_pages` (L526-L548) - Function
  - `scripts.repo.arch.mirror_to_vault` (L635-L637) - Function
- `scripts/repo/commands.py`
  - `scripts.repo.commands.LayerTargets` (L36-L41) - Class
  - `scripts.repo.commands._layer_errors` (L45-L50) - Function
  - `scripts.repo.commands._run_module_tier` (L79-L97) - Function
  - `scripts.repo.commands._mirror_to_vault` (L100-L114) - Function
  - `scripts.repo.commands._mirror_wiki` (L117-L127) - Function
  - `scripts.repo.commands._report_wiki` (L130-L147) - Function
  - `scripts.repo.commands.run_wiki` (L150-L177) - Function
  - `scripts.repo.commands.run_arch` (L194-L219) - Function
  - `scripts.repo.commands._announce_layer` (L222-L225) - Function
  - `scripts.repo.commands._map_status` (L241-L247) - Function
  - `scripts.repo.commands.run_all` (L250-L286) - Function
- `scripts/repo/graphify.py`
  - `scripts.repo.graphify.graph_baseline_exists` (L101-L104) - Function
- `scripts/repo/layers.py`
  - `scripts.repo.layers.rebuild_pinned` (L133-L153) - Function
- `scripts/repo/llm_wiki.py`
  - `scripts.repo.llm_wiki.prune_legacy_vault_mirror` (L855-L871) - Function
- `scripts/repo/modules.py`
  - `scripts.repo.modules.mirror_to_vault` (L728-L730) - Function
- `scripts/repo/options.py`
  - `scripts.repo.options.RunOptions` (L32-L40) - Class
  - `scripts.repo.options.resolve_mirror_vault` (L43-L58) - Function
  - `scripts.repo.options._prompt_ai_target` (L68-L85) - Function
  - `scripts.repo.options.resolve_ai_target` (L88-L102) - Function
- `scripts/repo/presets.py`
  - `scripts.repo.presets.resolve_preset` (L25-L33) - Function
- `scripts/repo/state.py`
  - `scripts.repo.state.baseline_head` (L119-L126) - Function
- `scripts/repo/summary.py`
  - `scripts.repo.summary.record` (L22-L24) - Function
  - `scripts.repo.summary.print_summary` (L27-L42) - Function
- `scripts/repo/vault.py`
  - `scripts.repo.vault.vault_available` (L20-L32) - Function
  - `scripts.repo.vault.repo_display_name` (L35-L42) - Function
  - `scripts.repo.vault.prune_markdown` (L45-L52) - Function
  - `scripts.repo.vault.mirror_markdown_tree` (L55-L67) - Function
  - `scripts.repo.vault.mirror_layer` (L70-L81) - Function

### Graph Data Model & Scope/Signature Domain [[Expand]](./Graph_Data_Model_Scope_Signature_Domain.md)
The typed domain model over graphify's raw graph.json and the surrounding scoping/signature logic. graph_data.py normalizes heterogeneous node/edge shapes into frozen GraphNode/GraphEdge/Graph dataclasses via parse_graph/load_model, providing the canonical graph structure the rest of the pipeline consumes. scope.py applies gitignore-style include/exclude scoping, and signature.py computes content signatures used for incremental/staleness detection. This is the data-model foundation that decouples the pipeline from graphify's version-specific output format.

**Related Classes/Methods**:

- `scripts.repo.graph_data.Graph`:114-118
- `scripts.repo.graph_data.parse_graph`:150-155
- `scripts.repo.graph_data.load_model`:158-161
- `scripts.repo.graph_data.GraphNode`:91-101
- `scripts.repo.graph_data.GraphEdge`:105-110

**Source Files:**

- `scripts/repo/arch.py`
  - `scripts.repo.arch._count_candidate_files` (L159-L175) - Function
- `scripts/repo/graph_data.py`
  - `scripts.repo.graph_data.read_graph_data` (L23-L31) - Function
  - `scripts.repo.graph_data.node_path` (L34-L50) - Function
  - `scripts.repo.graph_data.node_id` (L53-L63) - Function
  - `scripts.repo.graph_data.edge_endpoints` (L66-L75) - Function
  - `scripts.repo.graph_data.raw_edges` (L78-L81) - Function
  - `scripts.repo.graph_data.raw_nodes` (L84-L87) - Function
  - `scripts.repo.graph_data.GraphNode` (L91-L101) - Class
  - `scripts.repo.graph_data.GraphEdge` (L105-L110) - Class
  - `scripts.repo.graph_data.Graph` (L114-L118) - Class
  - `scripts.repo.graph_data._parse_node` (L121-L138) - Function
  - `scripts.repo.graph_data._parse_edge` (L141-L147) - Function
  - `scripts.repo.graph_data.parse_graph` (L150-L155) - Function
  - `scripts.repo.graph_data.load_model` (L158-L161) - Function
- `scripts/repo/index.py`
  - `scripts.repo.index._source_prose_files` (L253-L279) - Function
- `scripts/repo/llm_wiki.py`
  - `scripts.repo.llm_wiki._read_nodes` (L210-L227) - Function
  - `scripts.repo.llm_wiki._build_adjacency` (L230-L245) - Function
  - `scripts.repo.llm_wiki.load_graph` (L248-L258) - Function
  - `scripts.repo.llm_wiki.is_documentable` (L261-L292) - Function
  - `scripts.repo.llm_wiki._documentable_candidates` (L506-L516) - Function
  - `scripts.repo.llm_wiki.documentable_files` (L519-L529) - Function
- `scripts/repo/scope.py`
  - `scripts.repo.scope.Scope` (L59-L91) - Class
  - `scripts.repo.scope.Scope.is_empty` (L66-L67) - Method
  - `scripts.repo.scope.Scope.matches` (L69-L81) - Method
  - `scripts.repo.scope.Scope.describe` (L83-L91) - Method
  - `scripts.repo.scope._spec` (L97-L111) - Function
  - `scripts.repo.scope._pattern_factory` (L114-L127) - Function
  - `scripts.repo.scope.scope_file` (L130-L131) - Function
  - `scripts.repo.scope._clean` (L134-L140) - Function
  - `scripts.repo.scope.load` (L143-L162) - Function
  - `scripts.repo.scope.save` (L165-L174) - Function
  - `scripts.repo.scope._split_patterns` (L177-L179) - Function
  - `scripts.repo.scope._prompt_patterns` (L182-L197) - Function
  - `scripts.repo.scope.resolve` (L200-L255) - Function
- `scripts/shared/cli.py`
  - `scripts.shared.cli.decide_can_prompt` (L26-L35) - Function
  - `scripts.shared.cli.can_prompt` (L38-L40) - Function
