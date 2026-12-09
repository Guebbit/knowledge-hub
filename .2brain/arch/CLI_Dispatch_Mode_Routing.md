---
tags:
  - 2brain
  - 2brain/arch
  - project/knowledge-hub
type: architecture
component: CLI_Dispatch_Mode_Routing
---

```mermaid
graph LR
    Vault_Ingestion_CLI_Note_Generation_Engine["Vault Ingestion CLI & Note Generation Engine"]
    Repo_Pipeline_Command_Execution_Layer_Orchestration["Repo Pipeline Command Execution & Layer Orchestration"]
    Vault_Ingestion_CLI_Note_Generation_Engine -- "calls" --> Repo_Pipeline_Command_Execution_Layer_Orchestration
    Repo_Pipeline_Command_Execution_Layer_Orchestration -- "calls" --> Vault_Ingestion_CLI_Note_Generation_Engine
```

## Details

The entry point and command dispatcher that parses CLI arguments, resolves the LLM target, and routes to exactly one mode handler. For the vault flow, it supports single-topic generation, chain mode (multiple topics), file digestion, merge, rework, and relink operations — each optionally expanding into subtopic planning via _explore_subtopics. For the repo flow, it dispatches subcommands (graph, wiki, arch, map, all, query, structure, remember, reindex, check, hook) to the appropriate layer command. It also builds the vault index (all note titles) for wikilink context injection and manages the _SubtopicContext dataclass that controls how subtopics draw on source material.

### Vault Ingestion CLI & Note Generation Engine
The vault-flow entry point and note-generation engine. It owns the argparse-based CLI surface for the vault ingestion path (single topic, chain, digest, merge, rework, relink, relink-all), resolves the LLM target from presets, dispatches to exactly one mode handler, and orchestrates subtopic planning via the _SubtopicContext dataclass. It also provides the vault index (all note titles) for wikilink context injection and the brain package's LLM generation/digestion primitives (generate_note, digest_note, plan_notes, link_note) that every mode handler calls. The readers module supplies multi-format source ingestion (PDF, audio, HTML, text) feeding into the digest path.

**Related Classes/Methods**:

- `scripts.main._dispatch`:367-380
- `scripts.main._build_parser`:179-214
- `scripts.main._explore_subtopics`:148-165
- `scripts.main._SubtopicContext`:124-134

**Source Files:**

- `scripts/brain/builder.py`
  - `scripts.brain.builder.Generated` (L129-L135) - Class
  - `scripts.brain.builder.generate_note` (L138-L141) - Function
  - `scripts.brain.builder.digest_note` (L144-L151) - Function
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
- `scripts/shared/utils.py`
  - `scripts.shared.utils.die` (L19-L29) - Function
  - `scripts.shared.utils.slugify` (L37-L47) - Function

### Repo Pipeline Command Execution & Layer Orchestration
The repo-flow command execution layer. It owns the subcommand handlers (_cmd_all, _cmd_graph, _cmd_wiki, _cmd_arch, _cmd_reindex, _cmd_remember, _cmd_query, _cmd_structure, _cmd_check, _cmd_hook) that resolve per-layer LLM targets from presets, build RunOptions (AI target, force-all, plan-only, mirror-vault), and invoke the layer command functions (run_all, run_wiki, run_arch, run_graph, run_map). The LayerTargets dataclass carries the per-layer LlmTarget triple for all runs. The component also includes the wiki generation engine (llm_wiki.generate), the architecture layer (arch._count_candidate_files), the semantic index builder (index._source_prose_files), and the preset/options resolution logic that every layer command depends on.

**Related Classes/Methods**:

- `scripts.repo._cmd_all`:114-142
- `scripts.repo.commands.LayerTargets`:36-41
- `scripts.repo._target_for`:86-88
- `scripts.repo.options.RunOptions`:32-40

**Source Files:**

- `scripts/brain/builder.py`
  - `scripts.brain.builder.plan_notes` (L154-L162) - Function
- `scripts/repo.py`
  - `scripts.repo._target_for` (L86-L88) - Function
  - `scripts.repo._announce_target` (L91-L93) - Function
  - `scripts.repo._run_options` (L102-L111) - Function
  - `scripts.repo._cmd_all` (L114-L142) - Function
  - `scripts.repo._cmd_all.settle` (L131-L135) - Function
  - `scripts.repo._cmd_graph` (L145-L152) - Function
  - `scripts.repo._cmd_reindex` (L165-L172) - Function
  - `scripts.repo._cmd_remember` (L191-L198) - Function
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
