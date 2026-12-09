---
tags:
  - 2brain
  - 2brain/arch
  - project/knowledge-hub
type: architecture
component: CLI_Dispatch_Pipeline_Orchestration
---

```mermaid
graph LR
    CLI_Dispatch_Mode_Routing["CLI Dispatch & Mode Routing"]
    Repo_Layer_Execution_Engine["Repo Layer Execution Engine"]
    Wiki_Page_Generation_Validation_Core["Wiki Page Generation & Validation Core"]
    CLI_Dispatch_Mode_Routing -- "Delegates pipeline execution with resolved LLM targets, options, and file scope" --> Repo_Layer_Execution_Engine
    CLI_Dispatch_Mode_Routing -- "Queries prose-file classification predicate for vault-ingestion file selection" --> Wiki_Page_Generation_Validation_Core
    Repo_Layer_Execution_Engine -- "calls" --> CLI_Dispatch_Mode_Routing
    Repo_Layer_Execution_Engine -- "Invokes per-file page generation as the wiki pipeline stage, receiving a summary back" --> Wiki_Page_Generation_Validation_Core
    Wiki_Page_Generation_Validation_Core -- "calls" --> CLI_Dispatch_Mode_Routing
    Wiki_Page_Generation_Validation_Core -- "calls" --> Repo_Layer_Execution_Engine
    click CLI_Dispatch_Mode_Routing href "./CLI_Dispatch_Mode_Routing.md" "Details"
    click Repo_Layer_Execution_Engine href "./Repo_Layer_Execution_Engine.md" "Details"
    click Wiki_Page_Generation_Validation_Core href "./Wiki_Page_Generation_Validation_Core.md" "Details"
```

## Details

The entry point and command dispatcher that parses CLI arguments, resolves the target, and drives the two top-level flows — vault ingestion (brain) and the repo intelligence chain (graph → wiki → arch → map) — including subtopic generation and vault index building.

### CLI Dispatch & Mode Routing [[Expand]](./CLI_Dispatch_Mode_Routing.md)
The entry point and command dispatcher that parses CLI arguments, resolves the LLM target, and routes to exactly one mode handler. For the vault flow, it supports single-topic generation, chain mode (multiple topics), file digestion, merge, rework, and relink operations — each optionally expanding into subtopic planning via _explore_subtopics. For the repo flow, it dispatches subcommands (graph, wiki, arch, map, all, query, structure, remember, reindex, check, hook) to the appropriate layer command. It also builds the vault index (all note titles) for wikilink context injection and manages the _SubtopicContext dataclass that controls how subtopics draw on source material.

**Related Classes/Methods**:

- `scripts.main._dispatch`:367-380
- `scripts.main._build_parser`:179-214
- `scripts.main._explore_subtopics`:148-165
- `scripts.main._build_vault_index`:81-87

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
  - `scripts.repo._run_options` (L102-L111) - Function
  - `scripts.repo._cmd_all` (L114-L142) - Function
  - `scripts.repo._cmd_all.settle` (L131-L135) - Function
  - `scripts.repo._cmd_graph` (L145-L152) - Function
  - `scripts.repo._cmd_reindex` (L165-L172) - Function
  - `scripts.repo._cmd_remember` (L191-L198) - Function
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
  - `scripts.repo.arch._count_candidate_files` (L159-L175) - Function
- `scripts/repo/commands.py`
  - `scripts.repo.commands.LayerTargets` (L36-L41) - Class
- `scripts/repo/index.py`
  - `scripts.repo.index._source_prose_files` (L253-L279) - Function
- `scripts/repo/llm_wiki.py`
  - `scripts.repo.llm_wiki.is_documentable` (L261-L292) - Function
  - `scripts.repo.llm_wiki._documentable_candidates` (L506-L516) - Function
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
- `scripts/repo/vault.py`
  - `scripts.repo.vault.vault_available` (L20-L32) - Function
- `scripts/shared/cli.py`
  - `scripts.shared.cli.decide_can_prompt` (L26-L35) - Function
  - `scripts.shared.cli.can_prompt` (L38-L40) - Function
  - `scripts.shared.cli.preflight_credentials` (L43-L68) - Function
- `scripts/shared/providers.py`
  - `scripts.shared.providers.LlmTarget` (L37-L41) - Class
  - `scripts.shared.providers.local_fallback_target` (L93-L95) - Function
  - `scripts.shared.providers._fallback_target` (L98-L105) - Function
  - `scripts.shared.providers.call_llm` (L108-L122) - Function
- `scripts/shared/utils.py`
  - `scripts.shared.utils.die` (L19-L29) - Function
  - `scripts.shared.utils.slugify` (L37-L47) - Function

### Repo Layer Execution Engine [[Expand]](./Repo_Layer_Execution_Engine.md)
The execution engine that drives the repo intelligence chain (graph → wiki → arch → map). It resolves per-layer LLM targets, normalizes file scoping, invokes each layer's generator, folds results into the shared semantic index, mirrors human-facing pages into the vault, and reports run summaries. The arch layer integrates CodeBoarding (static analysis + LLM → Mermaid diagrams + component Markdown) with a deliberate swap seam for deprecation insurance. The wiki layer delegates to the page-generation core and then builds the module tier. The all command chains all four layers sequentially with per-layer error isolation.

**Related Classes/Methods**:

- `scripts.repo.commands.run_wiki`:150-177
- `scripts.repo.arch.ArchSummary`:552-562
- `scripts.repo.arch._run_codeboarding`:436-469
- `scripts.repo._announce_run`:96-99

**Source Files:**

- `scripts/repo.py`
  - `scripts.repo._announce_run` (L96-L99) - Function
  - `scripts.repo._cmd_wiki` (L201-L220) - Function
  - `scripts.repo._cmd_arch` (L223-L232) - Function
- `scripts/repo/arch.py`
  - `scripts.repo.arch.arch_dir` (L138-L140) - Function
  - `scripts.repo.arch._codeboarding_dir` (L143-L145) - Function
  - `scripts.repo.arch._has_baseline` (L148-L150) - Function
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
- `scripts/repo/llm_wiki.py`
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
- `scripts/repo/summary.py`
  - `scripts.repo.summary.record` (L22-L24) - Function
  - `scripts.repo.summary.print_summary` (L27-L42) - Function
- `scripts/repo/vault.py`
  - `scripts.repo.vault.repo_display_name` (L35-L42) - Function
  - `scripts.repo.vault.prune_markdown` (L45-L52) - Function
  - `scripts.repo.vault.mirror_markdown_tree` (L55-L67) - Function
  - `scripts.repo.vault.mirror_layer` (L70-L81) - Function
- `scripts/shared/progress.py`
  - `scripts.shared.progress.format_duration` (L19-L28) - Function
  - `scripts.shared.progress.Progress` (L31-L66) - Class
  - `scripts.shared.progress.Progress.__init__` (L39-L43) - Method
  - `scripts.shared.progress.Progress.elapsed` (L46-L47) - Method
  - `scripts.shared.progress.Progress._eta` (L49-L53) - Method
  - `scripts.shared.progress.Progress.step` (L55-L63) - Method
  - `scripts.shared.progress.Progress.summary` (L65-L66) - Method
- `scripts/shared/utils.py`
  - `scripts.shared.utils.now_iso` (L32-L34) - Function

### Wiki Page Generation & Validation Core [[Expand]](./Wiki_Page_Generation_Validation_Core.md)
The per-file wiki page generation engine with incremental state management. On every run it plans all documentable files (hashing only, no LLM), then classifies each page into a PageState (skip / regenerate / carry) based on source SHA-256 and graph-context SHA-256. Pages that need regeneration are sent to the LLM with a structured prompt (purpose, key elements, relationships, notes), validated against the repo's known file list and symbol inventory, and given one correction round if validation fails. The _apply_cheap_states path handles skip/carry decisions without any LLM call. model_size.py provides a weak_model_warning that adjusts expectations when a small local model is selected.

**Related Classes/Methods**:

- `scripts.repo.llm_wiki._generate_page`:336-360
- `scripts.repo.llm_wiki._apply_cheap_states`:629-638
- `scripts.repo.validate.validate_page`:248-262
- `scripts.shared.model_size.weak_model_warning`:52-60

**Source Files:**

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
- `scripts/shared/model_size.py`
  - `scripts.shared.model_size.parse_param_billions` (L34-L41) - Function
  - `scripts.shared.model_size.is_weak_model` (L44-L49) - Function
  - `scripts.shared.model_size.weak_model_warning` (L52-L60) - Function
