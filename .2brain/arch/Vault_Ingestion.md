---
tags:
  - 2brain
  - 2brain/arch
  - project/knowledge-hub
type: architecture
component: Vault_Ingestion
---

```mermaid
graph LR
    Note_Generation_Vault_Writer["Note Generation & Vault Writer"]
    CLI_Entry_Target_Resolution["CLI Entry & Target Resolution"]
    Note_Generation_Vault_Writer -- "Delegates error termination to CLI" --> CLI_Entry_Target_Resolution
    CLI_Entry_Target_Resolution -- "Dispatches mode execution" --> Note_Generation_Vault_Writer
```

## Details

The second-brain entry point: parses CLI args, resolves the active preset/provider, reads source files (text/PDF/audio/HTML), and builds/merges structured Obsidian notes into the vault.

### Note Generation & Vault Writer
The engine layer that turns a settled LlmTarget + parsed mode into concrete Obsidian notes on disk. _dispatch (the single routing point) selects exactly one of six mode handlers — _run_single, _run_chain, _run_merge, _run_rework, _run_relink, _run_relink_all — based on which flags are set. Each handler follows the same internal flow: resolve the target folder under VAULT_PATH, optionally load the vault title index for wikilink context, read the source via brain.readers.read_source, call the LLM through the provider abstraction, iterate subtopics via _explore_subtopics + _generate_subtopic for explore/split modes, and write the result with _write_note (slugified filename, YAML frontmatter, collision-safe date suffix). The merge handler reads multiple files and optionally splits the combined digest into subtopic notes. The relink handlers read existing notes, split frontmatter from body, pass the body through link_note with the vault index, and write back. This group owns all vault-facing I/O and note-structure logic.

**Related Classes/Methods**:

- `scripts.main._dispatch`:367-380
- `scripts.main._explore_subtopics`:148-165
- `scripts.main._run_single`:336-364
- `scripts.main._build_vault_index`:81-87
- `scripts.main._SubtopicContext`:124-134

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
  - `scripts.main._write_note` (L112-L120) - Function
  - `scripts.main._SubtopicContext` (L124-L134) - Class
  - `scripts.main._generate_subtopic` (L137-L145) - Function
  - `scripts.main._explore_subtopics` (L148-L165) - Function
  - `scripts.main._load_vault_titles` (L168-L174) - Function
  - `scripts.main._run_relink` (L221-L233) - Function
  - `scripts.main._run_relink_all` (L236-L252) - Function
  - `scripts.main._merge_folder` (L255-L260) - Function
  - `scripts.main._run_merge` (L263-L288) - Function
  - `scripts.main._run_rework` (L291-L302) - Function
  - `scripts.main._run_chain` (L305-L321) - Function
  - `scripts.main._single_source` (L324-L333) - Function
  - `scripts.main._run_single` (L336-L364) - Function
  - `scripts.main._dispatch` (L367-L380) - Function
- `scripts/shared/providers.py`
  - `scripts.shared.providers._fallback_target` (L98-L105) - Function
  - `scripts.shared.providers.call_llm` (L108-L122) - Function
- `scripts/shared/utils.py`
  - `scripts.shared.utils.slugify` (L37-L47) - Function

### CLI Entry & Target Resolution
The front-door layer of the Vault Ingestion subsystem. It builds the argparse parser (topics, --from-file, --explore, --split, --merge, --relink, --relink-all, --rework, --preset, --link, -f), validates that at least one mode is selected, resolves the active LlmTarget from either a named preset (.env PRESET_*) or the default provider/model, runs credential preflight (falling back to the local Ollama target when a cloud key is missing), and then hands the parsed Namespace + settled LlmTarget to the note engine via _dispatch. It also hosts the sibling CLI surfaces that share the same provider/config foundation: the repo intelligence pipeline command surface (repo.py) and the model manager (models.py). All three entry points converge on shared.providers.LlmTarget and shared.cli.preflight_credentials, making this group the single point where user intent is translated into a concrete provider/model pair.

**Related Classes/Methods**:

- `scripts.main._build_parser`:179-214
- `scripts.main._resolve_target`:101-109
- `scripts.main.main`:383-397
- `scripts.shared.providers.LlmTarget`:37-41
- `scripts.repo._add_graph_commands`:317-334

**Source Files:**

- `scripts/main.py`
  - `scripts.main._resolve_target` (L101-L109) - Function
  - `scripts.main._build_parser` (L179-L214) - Function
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
- `scripts/shared/cli.py`
  - `scripts.shared.cli.preflight_credentials` (L43-L68) - Function
- `scripts/shared/providers.py`
  - `scripts.shared.providers.LlmTarget` (L37-L41) - Class
  - `scripts.shared.providers.LlmError` (L44-L45) - Class
  - `scripts.shared.providers.MissingCredential` (L48-L49) - Class
  - `scripts.shared.providers.credential_problem` (L85-L90) - Function
  - `scripts.shared.providers.local_fallback_target` (L93-L95) - Function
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
  - `scripts.shared.utils.die` (L19-L29) - Function
