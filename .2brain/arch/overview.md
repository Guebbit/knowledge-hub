---
tags:
  - 2brain
  - 2brain/arch
  - project/knowledge-hub
type: architecture
component: overview
---

```mermaid
graph LR
    CLI_Dispatch_Pipeline_Orchestration["CLI Dispatch & Pipeline Orchestration"]
    Repo_Inspection_Graph_Query_Commands["Repo Inspection & Graph Query Commands"]
    Map_Visualization_Generation["Map & Visualization Generation"]
    Context_Index_Injection["Context Index & Injection"]
    Third_Party_Patching_Middleware["Third-Party Patching & Middleware"]
    CLI_Dispatch_Pipeline_Orchestration -- "LLM execution constrained by installed middleware at runtime" --> Third_Party_Patching_Middleware
    CLI_Dispatch_Pipeline_Orchestration -- "Orchestrates pipeline stages and read-only command dispatch" --> Repo_Inspection_Graph_Query_Commands
    CLI_Dispatch_Pipeline_Orchestration -- "Triggers index rebuild, memory operations, and pinned artifact refresh" --> Context_Index_Injection
    CLI_Dispatch_Pipeline_Orchestration -- "Invokes map-stage generation as the final pipeline step" --> Map_Visualization_Generation
    Repo_Inspection_Graph_Query_Commands -- "Delegates semantic queries and layer construction to the index engine" --> Context_Index_Injection
    Repo_Inspection_Graph_Query_Commands -- "calls" --> CLI_Dispatch_Pipeline_Orchestration
    Map_Visualization_Generation -- "calls" --> CLI_Dispatch_Pipeline_Orchestration
    Map_Visualization_Generation -- "Consumes graph data artifacts and shared inspection helpers" --> Repo_Inspection_Graph_Query_Commands
    Context_Index_Injection -- "calls" --> CLI_Dispatch_Pipeline_Orchestration
    Context_Index_Injection -- "Uses git state tracking and shared utilities for index maintenance" --> Repo_Inspection_Graph_Query_Commands
    Context_Index_Injection -- "Synchronizes browser-visible files during layer construction" --> Map_Visualization_Generation
    Third_Party_Patching_Middleware -- "Discovers tracked directories via shared git capture" --> Repo_Inspection_Graph_Query_Commands
    click CLI_Dispatch_Pipeline_Orchestration href "./CLI_Dispatch_Pipeline_Orchestration.md" "Details"
    click Repo_Inspection_Graph_Query_Commands href "./Repo_Inspection_Graph_Query_Commands.md" "Details"
    click Map_Visualization_Generation href "./Map_Visualization_Generation.md" "Details"
    click Context_Index_Injection href "./Context_Index_Injection.md" "Details"
    click Third_Party_Patching_Middleware href "./Third_Party_Patching_Middleware.md" "Details"
```

## Details

This is a local-first, containerized LLM orchestration tool that turns a code repository (and an Obsidian vault) into AI-ready context. The flow begins at the CLI Dispatch & Pipeline Orchestration component, which parses the command, resolves the target, and either runs the vault-ingestion path (brain builder + readers) or the repo intelligence chain. For the repo path, Repo Inspection & Graph Query Commands capture git state and answer structural/graph questions, while Map & Visualization Generation produces the module graph map rendered as Mermaid and HTML. The Context Index & Injection component then builds a chunked, IDF-weighted index and injects the resulting AI-ready context into the vault/start page, and the Third-Party Patching & Middleware component wraps the external codeboarding agent with a context budget and name-validation middleware to keep LLM execution bounded and stable. Together the components form a pipeline-centric, layered monolith with a pluggable LLM provider axis and a clear containerized system boundary.

### CLI Dispatch & Pipeline Orchestration [[Expand]](./CLI_Dispatch_Pipeline_Orchestration.md)
The entry point and command dispatcher that parses CLI arguments, resolves the target, and drives the two top-level flows — vault ingestion (brain) and the repo intelligence chain (graph → wiki → arch → map) — including subtopic generation and vault index building.

**Related Classes/Methods**:

- `scripts.main._dispatch`:367-380
- `scripts.main._build_parser`:179-214
- `scripts.main._run_chain`:305-321

**Source Files:**

- `scripts/brain/builder.py`
  - `scripts.brain.builder.Generated` (L129-L135) - Class
  - `scripts.brain.builder.generate_note` (L138-L141) - Function
  - `scripts.brain.builder.digest_note` (L144-L151) - Function
  - `scripts.brain.builder.plan_notes` (L154-L162) - Function
  - `scripts.brain.builder.generate_note_with_context` (L165-L173) - Function
  - `scripts.brain.builder.digest_subtopic` (L176-L190) - Function
  - `scripts.brain.builder.link_note` (L193-L196) - Function
  - `scripts.brain.builder.build_frontmatter` (L199-L210) - Function
  - `scripts.brain.builder._yaml_quote` (L213-L221) - Function
  - `scripts.brain.builder._build_extra` (L226-L228) - Function
  - `scripts.brain.builder._build_vault_context` (L231-L236) - Function
  - `scripts.brain.builder._generate` (L239-L243) - Function
  - `scripts.brain.builder._strip_field` (L246-L257) - Function
  - `scripts.brain.builder._parse_response` (L260-L274) - Function
- `scripts/brain/readers.py`
  - `scripts.brain.readers.read_source` (L19-L24) - Function
  - `scripts.brain.readers._read_text` (L30-L32) - Function
  - `scripts.brain.readers._read_html` (L71-L80) - Function
- `scripts/main.py`
  - `scripts.main._parse_frontmatter` (L60-L73) - Function
  - `scripts.main._title_from_filename` (L76-L78) - Function
  - `scripts.main._build_vault_index` (L81-L87) - Function
  - `scripts.main._split_frontmatter` (L90-L98) - Function
  - `scripts.main._resolve_target` (L101-L109) - Function
  - `scripts.main._write_note` (L112-L120) - Function
  - `scripts.main._SubtopicContext` (L124-L134) - Class
  - `scripts.main._generate_subtopic` (L137-L145) - Function
  - `scripts.main._explore_subtopics` (L148-L165) - Function
  - `scripts.main._load_vault_titles` (L168-L174) - Function
  - `scripts.main._build_parser` (L179-L214) - Function
  - `scripts.main._run_relink` (L221-L233) - Function
  - `scripts.main._run_relink_all` (L236-L252) - Function
  - `scripts.main._merge_folder` (L255-L260) - Function
  - `scripts.main._run_merge` (L263-L288) - Function
  - `scripts.main._run_rework` (L291-L302) - Function
  - `scripts.main._run_chain` (L305-L321) - Function
  - `scripts.main._single_source` (L324-L333) - Function
  - `scripts.main._run_single` (L336-L364) - Function
  - `scripts.main._dispatch` (L367-L380) - Function
  - `scripts.main.main` (L383-L397) - Function
- `scripts/models.py`
  - `scripts.models.cmd_pull` (L22-L41) - Function
  - `scripts.models.cmd_list` (L44-L60) - Function
  - `scripts.models.cmd_delete` (L63-L75) - Function
  - `scripts.models._usage` (L78-L81) - Function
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
  - `scripts.repo._with_default_command` (L251-L259) - Function
  - `scripts.repo._add_repo_argument` (L262-L264) - Function
  - `scripts.repo._add_ai_target` (L267-L269) - Function
  - `scripts.repo._add_preset` (L272-L274) - Function
  - `scripts.repo._add_scope_arguments` (L277-L281) - Function
  - `scripts.repo._add_mirror_vault` (L284-L292) - Function
  - `scripts.repo._add_force_all` (L295-L297) - Function
  - `scripts.repo._add_plan` (L300-L302) - Function
  - `scripts.repo._add_all_command` (L305-L314) - Function
  - `scripts.repo._add_graph_commands` (L317-L334) - Function
  - `scripts.repo._add_memory_commands` (L337-L361) - Function
  - `scripts.repo._add_map_command` (L364-L370) - Function
  - `scripts.repo._add_llm_layer_commands` (L373-L392) - Function
  - `scripts.repo._build_parser` (L395-L407) - Function
  - `scripts.repo.main` (L410-L423) - Function
- `scripts/repo/arch.py`
  - `scripts.repo.arch.arch_dir` (L138-L140) - Function
  - `scripts.repo.arch._codeboarding_dir` (L143-L145) - Function
  - `scripts.repo.arch._has_baseline` (L148-L150) - Function
  - `scripts.repo.arch._count_candidate_files` (L159-L175) - Function
  - `scripts.repo.arch._estimated_seconds` (L178-L179) - Function
  - `scripts.repo.arch._print_estimate` (L182-L187) - Function
  - `scripts.repo.arch._require_key` (L190-L198) - Function
  - `scripts.repo.arch._provider_credentials` (L201-L226) - Function
  - `scripts.repo.arch._timeout_env` (L229-L244) - Function
  - `scripts.repo.arch._window_env` (L247-L265) - Function
  - `scripts.repo.arch._provider_env` (L268-L289) - Function
  - `scripts.repo.arch._context_window` (L292-L307) - Function
  - `scripts.repo.arch._read_chunk_lines` (L322-L323) - Function
  - `scripts.repo.arch._codeboarding_python` (L326-L342) - Function
  - `scripts.repo.arch._render_markdown` (L345-L367) - Function
  - `scripts.repo.arch._requires_full_analysis` (L381-L382) - Function
  - `scripts.repo.arch._parse_step` (L389-L397) - Function
  - `scripts.repo.arch._print_step_progress` (L400-L406) - Function
  - `scripts.repo.arch._run_codeboarding_once` (L409-L433) - Function
  - `scripts.repo.arch._run_codeboarding` (L436-L469) - Function
  - `scripts.repo.arch._rendered_pages` (L472-L477) - Function
  - `scripts.repo.arch._clean_page` (L486-L501) - Function
  - `scripts.repo.arch._page_frontmatter` (L504-L523) - Function
  - `scripts.repo.arch._mirror_pages` (L526-L548) - Function
  - `scripts.repo.arch.ArchSummary` (L552-L562) - Class
  - `scripts.repo.arch._plan_summary` (L565-L571) - Function
  - `scripts.repo.arch.generate` (L574-L632) - Function
  - `scripts.repo.arch.mirror_to_vault` (L635-L637) - Function
- `scripts/repo/commands.py`
  - `scripts.repo.commands.LayerTargets` (L36-L41) - Class
  - `scripts.repo.commands._layer_errors` (L45-L50) - Function
  - `scripts.repo.commands._run_module_tier` (L79-L97) - Function
  - `scripts.repo.commands._mirror_to_vault` (L100-L114) - Function
  - `scripts.repo.commands._mirror_wiki` (L117-L127) - Function
  - `scripts.repo.commands._report_wiki` (L130-L147) - Function
  - `scripts.repo.commands.run_wiki` (L150-L177) - Function
  - `scripts.repo.commands._arch_timing_record` (L180-L191) - Function
  - `scripts.repo.commands.run_arch` (L194-L219) - Function
  - `scripts.repo.commands._announce_layer` (L222-L225) - Function
  - `scripts.repo.commands._map_status` (L241-L247) - Function
  - `scripts.repo.commands.run_all` (L250-L286) - Function
- `scripts/repo/graphify.py`
  - `scripts.repo.graphify.graph_baseline_exists` (L101-L104) - Function
- `scripts/repo/index.py`
  - `scripts.repo.index._source_prose_files` (L253-L279) - Function
- `scripts/repo/llm_wiki.py`
  - `scripts.repo.llm_wiki.llm_wiki_dir` (L117-L119) - Function
  - `scripts.repo.llm_wiki.render_frontmatter` (L122-L127) - Function
  - `scripts.repo.llm_wiki.split_frontmatter` (L130-L160) - Function
  - `scripts.repo.llm_wiki.page_frontmatter` (L163-L169) - Function
  - `scripts.repo.llm_wiki.page_path_for` (L172-L184) - Function
  - `scripts.repo.llm_wiki._hash_bytes` (L187-L188) - Function
  - `scripts.repo.llm_wiki._ranked_neighbors` (L191-L193) - Function
  - `scripts.repo.llm_wiki.render_graph_context` (L196-L198) - Function
  - `scripts.repo.llm_wiki._context_hash` (L201-L207) - Function
  - `scripts.repo.llm_wiki.is_documentable` (L261-L292) - Function
  - `scripts.repo.llm_wiki.is_prose` (L295-L302) - Function
  - `scripts.repo.llm_wiki._truncation_marker` (L305-L307) - Function
  - `scripts.repo.llm_wiki._read_truncated` (L310-L315) - Function
  - `scripts.repo.llm_wiki._model_label` (L318-L320) - Function
  - `scripts.repo.llm_wiki.PageResult` (L324-L333) - Class
  - `scripts.repo.llm_wiki._generate_page` (L336-L360) - Function
  - `scripts.repo.llm_wiki._generate_overview` (L363-L375) - Function
  - `scripts.repo.llm_wiki._prune_stale_pages` (L378-L395) - Function
  - `scripts.repo.llm_wiki.PageState` (L398-L405) - Class
  - `scripts.repo.llm_wiki.classify_page` (L408-L422) - Function
  - `scripts.repo.llm_wiki.PagePlan` (L426-L439) - Class
  - `scripts.repo.llm_wiki.PagePlan.needs_llm` (L437-L439) - Method
  - `scripts.repo.llm_wiki.PageCounts` (L443-L472) - Class
  - `scripts.repo.llm_wiki.PageCounts.render` (L458-L464) - Method
  - `scripts.repo.llm_wiki.PageCounts.render_checks` (L466-L472) - Method
  - `scripts.repo.llm_wiki.count_states` (L475-L484) - Function
  - `scripts.repo.llm_wiki.WikiSummary` (L488-L503) - Class
  - `scripts.repo.llm_wiki._documentable_candidates` (L506-L516) - Function
  - `scripts.repo.llm_wiki._pages_by_hash` (L532-L539) - Function
  - `scripts.repo.llm_wiki._rename_origin` (L542-L559) - Function
  - `scripts.repo.llm_wiki._plan_one` (L562-L575) - Function
  - `scripts.repo.llm_wiki._plan_pages` (L578-L605) - Function
  - `scripts.repo.llm_wiki._stamp` (L608-L614) - Function
  - `scripts.repo.llm_wiki._carry_page` (L617-L626) - Function
  - `scripts.repo.llm_wiki._apply_cheap_states` (L629-L638) - Function
  - `scripts.repo.llm_wiki._write_page` (L641-L658) - Function
  - `scripts.repo.llm_wiki.WriteOutcome` (L662-L669) - Class
  - `scripts.repo.llm_wiki._write_pages` (L672-L704) - Function
  - `scripts.repo.llm_wiki._warn_if_weak_model` (L707-L711) - Function
  - `scripts.repo.llm_wiki._write_overview` (L714-L728) - Function
  - `scripts.repo.llm_wiki._report_plan` (L731-L739) - Function
  - `scripts.repo.llm_wiki.generate` (L742-L825) - Function
  - `scripts.repo.llm_wiki.read_pages` (L828-L852) - Function
  - `scripts.repo.llm_wiki.prune_legacy_vault_mirror` (L855-L871) - Function
- `scripts/repo/map_command.py`
  - `scripts.repo.map_command._module_summaries` (L58-L67) - Function
- `scripts/repo/modules.py`
  - `scripts.repo.modules.modules_dir` (L115-L116) - Function
  - `scripts.repo.modules._cache_file` (L119-L120) - Function
  - `scripts.repo.modules.page_name_for` (L123-L137) - Function
  - `scripts.repo.modules.index_name_for` (L140-L142) - Function
  - `scripts.repo.modules.module_title` (L145-L146) - Function
  - `scripts.repo.modules.module_adjacency` (L288-L304) - Function
  - `scripts.repo.modules.file_purpose` (L310-L318) - Function
  - `scripts.repo.modules._member_digest` (L321-L328) - Function
  - `scripts.repo.modules._load_cache` (L331-L340) - Function
  - `scripts.repo.modules._save_cache` (L343-L349) - Function
  - `scripts.repo.modules._count_label` (L352-L353) - Function
  - `scripts.repo.modules._mermaid_id` (L356-L358) - Function
  - `scripts.repo.modules._edge_pairs` (L361-L364) - Function
  - `scripts.repo.modules._mermaid_overview` (L367-L400) - Function
  - `scripts.repo.modules._mermaid_local` (L403-L426) - Function
  - `scripts.repo.modules._frontmatter` (L429-L440) - Function
  - `scripts.repo.modules._wikilinks` (L443-L449) - Function
  - `scripts.repo.modules._render_note` (L452-L490) - Function
  - `scripts.repo.modules._render_index` (L493-L524) - Function
  - `scripts.repo.modules.ModuleSummary` (L528-L537) - Class
  - `scripts.repo.modules._Tier` (L541-L549) - Class
  - `scripts.repo.modules._module_prompt` (L552-L562) - Function
  - `scripts.repo.modules._stale_modules` (L565-L576) - Function
  - `scripts.repo.modules._report_plan` (L579-L584) - Function
  - `scripts.repo.modules._write_bodies` (L587-L608) - Function
  - `scripts.repo.modules._write_notes` (L611-L627) - Function
  - `scripts.repo.modules._write_index` (L630-L664) - Function
  - `scripts.repo.modules.generate` (L667-L725) - Function
  - `scripts.repo.modules.mirror_to_vault` (L728-L730) - Function
- `scripts/repo/options.py`
  - `scripts.repo.options.RunOptions` (L32-L40) - Class
  - `scripts.repo.options.resolve_mirror_vault` (L43-L58) - Function
  - `scripts.repo.options._prompt_ai_target` (L68-L85) - Function
  - `scripts.repo.options.resolve_ai_target` (L88-L102) - Function
- `scripts/repo/presets.py`
  - `scripts.repo.presets.resolve_preset` (L25-L33) - Function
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
- `scripts/repo/summary.py`
  - `scripts.repo.summary.record` (L22-L24) - Function
  - `scripts.repo.summary.print_summary` (L27-L42) - Function
- `scripts/repo/validate.py`
  - `scripts.repo.validate.CheckKind` (L49-L56) - Class
  - `scripts.repo.validate.Problem` (L60-L66) - Class
  - `scripts.repo.validate.KnownFiles` (L70-L88) - Class
  - `scripts.repo.validate.KnownFiles.from_paths` (L84-L88) - Method
  - `scripts.repo.validate._sections` (L91-L98) - Function
  - `scripts.repo.validate._closest` (L101-L104) - Function
  - `scripts.repo.validate.check_structure` (L107-L125) - Function
  - `scripts.repo.validate._symbol_names` (L128-L135) - Function
  - `scripts.repo.validate.check_symbols` (L138-L154) - Function
  - `scripts.repo.validate._mentioned_paths` (L157-L159) - Function
  - `scripts.repo.validate._is_known_path` (L162-L169) - Function
  - `scripts.repo.validate.check_relationships` (L172-L185) - Function
  - `scripts.repo.validate._suggest_path` (L188-L198) - Function
  - `scripts.repo.validate._existing_path` (L201-L211) - Function
  - `scripts.repo.validate._repo_looking_paths` (L214-L217) - Function
  - `scripts.repo.validate.check_paths` (L220-L235) - Function
  - `scripts.repo.validate.check_empty_sections` (L238-L245) - Function
  - `scripts.repo.validate.validate_page` (L248-L262) - Function
  - `scripts.repo.validate.format_problems` (L265-L271) - Function
  - `scripts.repo.validate.correction_prompt` (L274-L282) - Function
- `scripts/repo/vault.py`
  - `scripts.repo.vault.vault_available` (L20-L32) - Function
  - `scripts.repo.vault.repo_display_name` (L35-L42) - Function
  - `scripts.repo.vault.prune_markdown` (L45-L52) - Function
  - `scripts.repo.vault.mirror_markdown_tree` (L55-L67) - Function
  - `scripts.repo.vault.mirror_layer` (L70-L81) - Function
- `scripts/shared/cli.py`
  - `scripts.shared.cli.decide_can_prompt` (L26-L35) - Function
  - `scripts.shared.cli.can_prompt` (L38-L40) - Function
  - `scripts.shared.cli.preflight_credentials` (L43-L68) - Function
- `scripts/shared/model_size.py`
  - `scripts.shared.model_size.parse_param_billions` (L34-L41) - Function
  - `scripts.shared.model_size.is_weak_model` (L44-L49) - Function
  - `scripts.shared.model_size.weak_model_warning` (L52-L60) - Function
- `scripts/shared/progress.py`
  - `scripts.shared.progress.format_duration` (L19-L28) - Function
  - `scripts.shared.progress.Progress` (L31-L66) - Class
  - `scripts.shared.progress.Progress.__init__` (L39-L43) - Method
  - `scripts.shared.progress.Progress.elapsed` (L46-L47) - Method
  - `scripts.shared.progress.Progress._eta` (L49-L53) - Method
  - `scripts.shared.progress.Progress.step` (L55-L63) - Method
  - `scripts.shared.progress.Progress.summary` (L65-L66) - Method
- `scripts/shared/providers.py`
  - `scripts.shared.providers.LlmTarget` (L37-L41) - Class
  - `scripts.shared.providers.local_fallback_target` (L93-L95) - Function
  - `scripts.shared.providers._fallback_target` (L98-L105) - Function
  - `scripts.shared.providers.call_llm` (L108-L122) - Function
- `scripts/shared/utils.py`
  - `scripts.shared.utils.die` (L19-L29) - Function
  - `scripts.shared.utils.now_iso` (L32-L34) - Function
  - `scripts.shared.utils.slugify` (L37-L47) - Function

### Repo Inspection & Graph Query Commands [[Expand]](./Repo_Inspection_Graph_Query_Commands.md)
The read-only repo command surface (check, hook, query, structure) that captures git state, normalizes target files, and answers structural/graph questions by reading graph data, labels, and query results.

**Related Classes/Methods**:

- `scripts.repo._cmd_query`:175-178
- `scripts.repo._cmd_structure`:181-183
- `scripts.repo.git.capture`:13-21
- `scripts.repo.commands._normalize_target_files`:53-67

**Source Files:**

- `scripts/brain/readers.py`
  - `scripts.brain.readers._read_audio` (L35-L56) - Function
  - `scripts.brain.readers._read_pdf` (L59-L68) - Function
- `scripts/repo.py`
  - `scripts.repo._cmd_check` (L155-L157) - Function
  - `scripts.repo._cmd_hook` (L160-L162) - Function
  - `scripts.repo._cmd_query` (L175-L178) - Function
  - `scripts.repo._cmd_structure` (L181-L183) - Function
- `scripts/repo/commands.py`
  - `scripts.repo.commands._normalize_target_files` (L53-L67) - Function
  - `scripts.repo.commands._resolve_only` (L70-L76) - Function
- `scripts/repo/floorplan.py`
  - `scripts.repo.floorplan._git_step` (L38-L43) - Function
  - `scripts.repo.floorplan._fetch_pinned` (L55-L71) - Function
- `scripts/repo/git.py`
  - `scripts.repo.git.capture` (L13-L21) - Function
  - `scripts.repo.git.output` (L24-L29) - Function
  - `scripts.repo.git.in_repo` (L32-L34) - Function
  - `scripts.repo.git.resolve_head` (L37-L41) - Function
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
- `scripts/repo/graph_labels.py`
  - `scripts.repo.graph_labels.StampOutcome` (L38-L45) - Class
  - `scripts.repo.graph_labels.Stamp` (L49-L53) - Class
  - `scripts.repo.graph_labels.read_labels` (L56-L70) - Function
  - `scripts.repo.graph_labels._is_int_key` (L73-L79) - Function
  - `scripts.repo.graph_labels.community_ids` (L82-L88) - Function
  - `scripts.repo.graph_labels.labels_cover` (L91-L93) - Function
  - `scripts.repo.graph_labels.with_community_names` (L96-L111) - Function
  - `scripts.repo.graph_labels._write_atomically` (L114-L120) - Function
  - `scripts.repo.graph_labels.stamp_community_names` (L123-L137) - Function
- `scripts/repo/graph_query.py`
  - `scripts.repo.graph_query.Resolution` (L32-L39) - Class
  - `scripts.repo.graph_query.PathStep` (L43-L49) - Class
  - `scripts.repo.graph_query.node_dict` (L52-L61) - Function
  - `scripts.repo.graph_query._norm` (L64-L66) - Function
  - `scripts.repo.graph_query.resolve` (L69-L80) - Function
  - `scripts.repo.graph_query._resolution_error` (L83-L94) - Function
  - `scripts.repo.graph_query._undirected` (L97-L103) - Function
  - `scripts.repo.graph_query._community_sizes` (L106-L113) - Function
  - `scripts.repo.graph_query._file_degrees` (L116-L124) - Function
  - `scripts.repo.graph_query.overview` (L127-L137) - Function
  - `scripts.repo.graph_query._stem` (L140-L142) - Function
  - `scripts.repo.graph_query._match_score` (L145-L154) - Function
  - `scripts.repo.graph_query.find` (L157-L162) - Function
  - `scripts.repo.graph_query._primary` (L165-L170) - Function
  - `scripts.repo.graph_query._boundary_edges` (L173-L185) - Function
  - `scripts.repo.graph_query._community_of` (L188-L191) - Function
  - `scripts.repo.graph_query.show` (L194-L212) - Function
  - `scripts.repo.graph_query.shortest_path` (L215-L228) - Function
  - `scripts.repo.graph_query._unwind` (L231-L244) - Function
  - `scripts.repo.graph_query._step_dict` (L247-L249) - Function
  - `scripts.repo.graph_query._files_along` (L252-L258) - Function
  - `scripts.repo.graph_query.path` (L261-L283) - Function
- `scripts/repo/graphify.py`
  - `scripts.repo.graphify.run_with_heartbeat` (L62-L85) - Function
  - `scripts.repo.graphify.run_with_heartbeat._tick` (L74-L77) - Function
  - `scripts.repo.graphify.graph_node_count` (L88-L98) - Function
  - `scripts.repo.graphify._graphify_env` (L107-L128) - Function
  - `scripts.repo.graphify._extract_command` (L131-L142) - Function
  - `scripts.repo.graphify._run_cluster_only` (L145-L173) - Function
  - `scripts.repo.graphify._stamp_names` (L176-L187) - Function
  - `scripts.repo.graphify.run_graphify` (L190-L212) - Function
  - `scripts.repo.graphify.rewrite_graph_freshness_advice` (L215-L238) - Function
  - `scripts.repo.graphify.neutralize_graphify_advice` (L241-L253) - Function
- `scripts/repo/hook.py`
  - `scripts.repo.hook._hook_excludes_block` (L22-L23) - Function
  - `scripts.repo.hook.hook_body` (L29-L67) - Function
  - `scripts.repo.hook.hook_is_ours` (L70-L77) - Function
  - `scripts.repo.hook._git_common_dir` (L80-L86) - Function
  - `scripts.repo.hook._is_tracked` (L89-L90) - Function
  - `scripts.repo.hook.hooks_target` (L93-L122) - Function
  - `scripts.repo.hook._hook_decision` (L125-L145) - Function
  - `scripts.repo.hook._display_hook_path` (L148-L152) - Function
  - `scripts.repo.hook._print_hook_note` (L155-L167) - Function
  - `scripts.repo.hook.install_hook` (L170-L192) - Function
  - `scripts.repo.hook._add_to_info_exclude` (L195-L206) - Function
  - `scripts.repo.hook.offer_hook` (L209-L254) - Function
- `scripts/repo/layers.py`
  - `scripts.repo.layers.rebuild_at_head` (L156-L163) - Function
  - `scripts.repo.layers.run_graph` (L166-L175) - Function
  - `scripts.repo.layers._load_structure_graph` (L219-L224) - Function
  - `scripts.repo.layers._structure_answer` (L227-L235) - Function
  - `scripts.repo.layers._check_structure_args` (L238-L244) - Function
  - `scripts.repo.layers.run_structure` (L247-L257) - Function
  - `scripts.repo.layers._print_query_match` (L260-L265) - Function
  - `scripts.repo.layers.run_query` (L268-L285) - Function
- `scripts/repo/llm_wiki.py`
  - `scripts.repo.llm_wiki._read_nodes` (L210-L227) - Function
  - `scripts.repo.llm_wiki._build_adjacency` (L230-L245) - Function
  - `scripts.repo.llm_wiki.load_graph` (L248-L258) - Function
  - `scripts.repo.llm_wiki.documentable_files` (L519-L529) - Function
- `scripts/repo/map_command.py`
  - `scripts.repo.map_command._graph_or_error` (L86-L91) - Function
- `scripts/repo/options.py`
  - `scripts.repo.options._validated_ai_target` (L61-L65) - Function
- `scripts/repo/state.py`
  - `scripts.repo.state.state_file` (L37-L39) - Function
  - `scripts.repo.state.resolve_threshold` (L42-L47) - Function
  - `scripts.repo.state.write_state` (L50-L78) - Function
  - `scripts.repo.state.load_state` (L81-L93) - Function
  - `scripts.repo.state.read_state` (L96-L104) - Function
  - `scripts.repo.state.refresh_state_layers` (L107-L116) - Function
  - `scripts.repo.state.baseline_head` (L119-L126) - Function
  - `scripts.repo.state.arch_rate` (L129-L134) - Function
  - `scripts.repo.state.is_generated_path` (L137-L139) - Function
  - `scripts.repo.state.parse_porcelain_z` (L142-L158) - Function
  - `scripts.repo.state.changed_files_since` (L161-L174) - Function
  - `scripts.repo.state.check` (L177-L203) - Function
- `scripts/shared/providers.py`
  - `scripts.shared.providers.LlmError` (L44-L45) - Class
  - `scripts.shared.providers.MissingCredential` (L48-L49) - Class
  - `scripts.shared.providers.credential_problem` (L85-L90) - Function
  - `scripts.shared.providers._require_credential` (L125-L129) - Function
  - `scripts.shared.providers._call_ollama` (L137-L168) - Function
  - `scripts.shared.providers._call_anthropic` (L171-L188) - Function
  - `scripts.shared.providers._call_openai` (L191-L209) - Function
  - `scripts.shared.providers._run_cli` (L212-L224) - Function
  - `scripts.shared.providers._call_claude_code` (L227-L246) - Function
  - `scripts.shared.providers._parse_claude_json` (L249-L255) - Function
  - `scripts.shared.providers._claude_failure_detail` (L258-L271) - Function
  - `scripts.shared.providers._call_copilot_cli` (L274-L318) - Function
- `scripts/shared/utils.py`
  - `scripts.shared.utils.UserError` (L11-L16) - Class

### Map & Visualization Generation [[Expand]](./Map_Visualization_Generation.md)
The map-stage generator that builds the module graph map, prunes test trees, resolves kept modules and their nearest ancestors, and renders the result as Mermaid assets and an HTML view.

**Related Classes/Methods**:

- `scripts.repo._cmd_map`:186-188
- `scripts.repo.graph_map._kept_modules`:105-107
- `scripts.repo.graph_map._file_edges`:130-141

**Source Files:**

- `scripts/repo.py`
  - `scripts.repo._cmd_map` (L186-L188) - Function
- `scripts/repo/commands.py`
  - `scripts.repo.commands._run_map_step` (L228-L238) - Function
- `scripts/repo/floorplan.py`
  - `scripts.repo.floorplan._checkout_is_pinned` (L46-L52) - Function
  - `scripts.repo.floorplan.checkout_dir` (L74-L76) - Function
  - `scripts.repo.floorplan.pinned_scripts` (L79-L89) - Function
  - `scripts.repo.floorplan.run_script` (L92-L108) - Function
- `scripts/repo/graph_map.py`
  - `scripts.repo.graph_map.first_sentence` (L59-L66) - Function
  - `scripts.repo.graph_map._is_test_tree` (L69-L71) - Function
  - `scripts.repo.graph_map._nearest_kept_ancestor` (L74-L81) - Function
  - `scripts.repo.graph_map._node_ids` (L84-L102) - Function
  - `scripts.repo.graph_map._kept_modules` (L105-L107) - Function
  - `scripts.repo.graph_map._node` (L110-L127) - Function
  - `scripts.repo.graph_map._file_edges` (L130-L141) - Function
  - `scripts.repo.graph_map.to_architecture` (L144-L166) - Function
  - `scripts.repo.graph_map.to_descriptions` (L169-L181) - Function
  - `scripts.repo.graph_map.with_repo_name` (L184-L202) - Function
- `scripts/repo/html_view.py`
  - `scripts.repo.html_view.source_pages` (L69-L75) - Function
  - `scripts.repo.html_view.view_path` (L78-L81) - Function
  - `scripts.repo.html_view._resolve` (L84-L88) - Function
  - `scripts.repo.html_view._href` (L91-L94) - Function
  - `scripts.repo.html_view._inline` (L97-L112) - Function
  - `scripts.repo.html_view._inline.keep_code` (L101-L104) - Function
  - `scripts.repo.html_view._wikilink` (L115-L119) - Function
  - `scripts.repo.html_view._link` (L122-L128) - Function
  - `scripts.repo.html_view._table` (L131-L144) - Function
  - `scripts.repo.html_view._table.cells` (L134-L136) - Function
  - `scripts.repo.html_view._table.row` (L138-L141) - Function
  - `scripts.repo.html_view._list` (L147-L162) - Function
  - `scripts.repo.html_view._fence` (L165-L170) - Function
  - `scripts.repo.html_view._collect` (L173-L178) - Function
  - `scripts.repo.html_view._is_plain` (L181-L185) - Function
  - `scripts.repo.html_view.render_markdown` (L188-L195) - Function
  - `scripts.repo.html_view._block` (L198-L227) - Function
  - `scripts.repo.html_view._local_src` (L240-L242) - Function
  - `scripts.repo.html_view.render_page` (L245-L259) - Function
  - `scripts.repo.html_view._title` (L262-L264) - Function
  - `scripts.repo.html_view.write_views` (L267-L282) - Function
  - `scripts.repo.html_view._prune` (L285-L289) - Function
- `scripts/repo/map_command.py`
  - `scripts.repo.map_command._write_json` (L46-L49) - Function
  - `scripts.repo.map_command._code_files` (L52-L55) - Function
  - `scripts.repo.map_command._file_purposes` (L70-L72) - Function
  - `scripts.repo.map_command._real_repo_name` (L75-L77) - Function
  - `scripts.repo.map_command._rename_scan_repo` (L80-L83) - Function
  - `scripts.repo.map_command._host_url` (L94-L98) - Function
  - `scripts.repo.map_command._install_mermaid_or_warn` (L101-L108) - Function
  - `scripts.repo.map_command.run_map` (L111-L148) - Function
- `scripts/repo/mermaid_asset.py`
  - `scripts.repo.mermaid_asset._sri` (L40-L42) - Function
  - `scripts.repo.mermaid_asset.cached_path` (L45-L47) - Function
  - `scripts.repo.mermaid_asset._verified` (L50-L55) - Function
  - `scripts.repo.mermaid_asset.fetch_mermaid` (L58-L75) - Function
  - `scripts.repo.mermaid_asset.install_mermaid` (L78-L82) - Function
- `scripts/repo/modules.py`
  - `scripts.repo.modules._parent` (L149-L150) - Function
  - `scripts.repo.modules._directory_of` (L153-L166) - Function
  - `scripts.repo.modules._is_test_tree` (L169-L171) - Function
  - `scripts.repo.modules._subtree_index` (L174-L187) - Function
  - `scripts.repo.modules._split_into_modules` (L190-L206) - Function
  - `scripts.repo.modules._split_into_modules.visit` (L195-L203) - Function
  - `scripts.repo.modules._next_merge` (L209-L231) - Function
  - `scripts.repo.modules._merge_to_limit` (L234-L252) - Function
  - `scripts.repo.modules.select_modules` (L255-L274) - Function
  - `scripts.repo.modules._assign` (L277-L285) - Function
- `scripts/repo/start_page.py`
  - `scripts.repo.start_page.Shortcut` (L30-L35) - Class
  - `scripts.repo.start_page._view` (L59-L61) - Function
  - `scripts.repo.start_page._candidates` (L64-L77) - Function
  - `scripts.repo.start_page.existing_shortcuts` (L80-L82) - Function
  - `scripts.repo.start_page._item` (L85-L91) - Function
  - `scripts.repo.start_page.render_start_page` (L94-L110) - Function
  - `scripts.repo.start_page.refresh_browser_files` (L113-L118) - Function
  - `scripts.repo.start_page.write_start_page` (L121-L126) - Function

### Context Index & Injection [[Expand]](./Context_Index_Injection.md)
The context-bridge layer that builds a chunked, IDF-weighted index of repo artifacts, manages memory and layering, and injects AI-ready context into the vault/start page (with a graphify patch applied to support it).

**Related Classes/Methods**:

- `scripts.repo.index._build_chunk_records`:299-382
- `scripts.repo.index._compute_idf`:385-396
- `patches.graphify.apply._patch`:120-136

**Source Files:**

- `patches/graphify/apply.py`
  - `patches.graphify.apply._site_packages` (L115-L117) - Function
  - `patches.graphify.apply._patch` (L120-L136) - Function
  - `patches.graphify.apply.main` (L139-L142) - Function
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
  - `scripts.repo.layers.require_pipeline_artifacts` (L38-L44) - Function
  - `scripts.repo.layers._print_build_report` (L47-L61) - Function
  - `scripts.repo.layers._layer_records` (L64-L94) - Function
  - `scripts.repo.layers.build_layers` (L97-L130) - Function
  - `scripts.repo.layers.rebuild_pinned` (L133-L153) - Function
  - `scripts.repo.layers.run_reindex` (L178-L187) - Function
  - `scripts.repo.layers.run_remember` (L190-L208) - Function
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

### Third-Party Patching & Middleware [[Expand]](./Third_Party_Patching_Middleware.md)
The runtime patching layer that installs middleware into the external codeboarding agent — enforcing a context budget, unique-name validation, and read-file behavior — to constrain and stabilize the LLM execution environment.

**Related Classes/Methods**:

- `patches.codeboarding.apply.install_middleware`:268-277
- `patches.codeboarding.apply.patch_agent`:90-124
- `patches.codeboarding.context_budget.ContextBudgetMiddleware`:152-197

**Source Files:**

- `patches/codeboarding/apply.py`
  - `patches.codeboarding.apply._site_packages` (L64-L67) - Function
  - `patches.codeboarding.apply._patch` (L70-L87) - Function
  - `patches.codeboarding.apply.patch_agent` (L90-L124) - Function
  - `patches.codeboarding.apply.patch_read_file` (L127-L169) - Function
  - `patches.codeboarding.apply.patch_unique_names_save` (L172-L196) - Function
  - `patches.codeboarding.apply.patch_name_validator` (L199-L255) - Function
  - `patches.codeboarding.apply.install_unique_names` (L258-L265) - Function
  - `patches.codeboarding.apply.install_middleware` (L268-L277) - Function
  - `patches.codeboarding.apply.main` (L280-L288) - Function
- `patches/codeboarding/context_budget.py`
  - `patches.codeboarding.context_budget.context_window` (L87-L97) - Function
  - `patches.codeboarding.context_budget.stop_fraction` (L100-L111) - Function
  - `patches.codeboarding.context_budget.estimate_tokens` (L114-L115) - Function
  - `patches.codeboarding.context_budget._message_chars` (L118-L124) - Function
  - `patches.codeboarding.context_budget.conversation_usage` (L127-L149) - Function
  - `patches.codeboarding.context_budget.ContextBudgetMiddleware` (L152-L197) - Class
  - `patches.codeboarding.context_budget.ContextBudgetMiddleware.wrap_tool_call` (L157-L197) - Method
- `patches/codeboarding/unique_names.py`
  - `patches.codeboarding.unique_names.name_key` (L43-L45) - Function
  - `patches.codeboarding.unique_names.colliding_names` (L48-L56) - Function
  - `patches.codeboarding.unique_names._walk_breadth_first` (L59-L67) - Function
  - `patches.codeboarding.unique_names._free_name` (L70-L77) - Function
  - `patches.codeboarding.unique_names._rename_collisions` (L80-L88) - Function
  - `patches.codeboarding.unique_names._sync_relation_names` (L91-L96) - Function
  - `patches.codeboarding.unique_names.enforce_unique_names` (L99-L110) - Function
- `scripts/repo/execution.py`
  - `scripts.repo.execution.ExecutionFacts` (L63-L74) - Class
  - `scripts.repo.execution._read_facts` (L77-L91) - Function
  - `scripts.repo.execution.generate` (L94-L100) - Function
  - `scripts.repo.execution._read_package_scripts` (L103-L114) - Function
  - `scripts.repo.execution._read_make_targets` (L117-L135) - Function
  - `scripts.repo.execution._poetry_scripts` (L138-L151) - Function
  - `scripts.repo.execution._poe_scripts` (L154-L164) - Function
  - `scripts.repo.execution._read_pyproject_scripts` (L167-L180) - Function
  - `scripts.repo.execution._normalize_poe_task` (L183-L198) - Function
  - `scripts.repo.execution._string_dict` (L201-L203) - Function
  - `scripts.repo.execution._matches_script_keyword` (L206-L209) - Function
  - `scripts.repo.execution._workflow_name` (L212-L215) - Function
  - `scripts.repo.execution._read_block_scalar` (L218-L234) - Function
  - `scripts.repo.execution._read_run_command` (L237-L242) - Function
  - `scripts.repo.execution._scan_workflow` (L245-L260) - Function
  - `scripts.repo.execution._read_workflows` (L263-L278) - Function
  - `scripts.repo.execution._tracked_directories` (L281-L299) - Function
  - `scripts.repo.execution._walked_directories` (L302-L310) - Function
  - `scripts.repo.execution._is_migration_dir` (L313-L314) - Function
  - `scripts.repo.execution._read_migrations` (L317-L321) - Function
  - `scripts.repo.execution._ComposeReader` (L324-L385) - Class
  - `scripts.repo.execution._ComposeReader.__init__` (L334-L340) - Method
  - `scripts.repo.execution._ComposeReader.feed` (L342-L359) - Method
  - `scripts.repo.execution._ComposeReader._consume` (L361-L375) - Method
  - `scripts.repo.execution._ComposeReader._read_service_key` (L377-L385) - Method
  - `scripts.repo.execution._read_compose_services` (L388-L394) - Function
  - `scripts.repo.execution._discover_compose_files` (L397-L402) - Function
  - `scripts.repo.execution._read_compose_files` (L405-L407) - Function
  - `scripts.repo.execution._read_required_env` (L410-L432) - Function
  - `scripts.repo.execution._read_env_var_count` (L435-L443) - Function
  - `scripts.repo.execution._pyproject_command` (L446-L447) - Function
  - `scripts.repo.execution._canonical_commands` (L450-L463) - Function
  - `scripts.repo.execution._keyword_commands` (L466-L474) - Function
  - `scripts.repo.execution._quick_commands` (L477-L495) - Function
  - `scripts.repo.execution._render_service` (L498-L507) - Function
  - `scripts.repo.execution._render_compose` (L510-L522) - Function
  - `scripts.repo.execution._render_env` (L525-L533) - Function
  - `scripts.repo.execution._render_quick` (L536-L540) - Function
  - `scripts.repo.execution._render_scripts` (L543-L558) - Function
  - `scripts.repo.execution._render_workflow` (L561-L566) - Function
  - `scripts.repo.execution._render_workflows` (L569-L572) - Function
  - `scripts.repo.execution._render_migrations` (L575-L587) - Function
  - `scripts.repo.execution._render_markdown` (L590-L604) - Function
