---
tags:
  - 2brain
  - 2brain/arch
  - project/knowledge-hub
type: architecture
component: Architecture_Layer
---

```mermaid
graph LR
    CodeBoarding_Architecture_Driver["CodeBoarding Architecture Driver"]
    Per_File_Wiki_Planning_Engine["Per-File Wiki Planning Engine"]
    Module_Tier_Map_Aggregation["Module Tier & Map Aggregation"]
    CodeBoarding_Architecture_Driver -- "reuses the wiki tier's graph-loading and documentability predicates to compute the in-scope file count for dry-run duration estimates" --> Per_File_Wiki_Planning_Engine
    CodeBoarding_Architecture_Driver -- "calls" --> Module_Tier_Map_Aggregation
    Per_File_Wiki_Planning_Engine -- "Provides graph topology and documentability predicates for dry-run duration estimation" --> CodeBoarding_Architecture_Driver
    Per_File_Wiki_Planning_Engine -- "calls" --> Module_Tier_Map_Aggregation
    Module_Tier_Map_Aggregation -- "calls" --> CodeBoarding_Architecture_Driver
    Module_Tier_Map_Aggregation -- "reads per-file wiki pages to extract file purpose lines for the Floorplan visual map" --> Per_File_Wiki_Planning_Engine
    click CodeBoarding_Architecture_Driver href "./CodeBoarding_Architecture_Driver.md" "Details"
```

## Details

The architecture tier above the per-file wiki: drives CodeBoarding to produce narrative component pages and Mermaid diagrams, handling provider-credential scrubbing, incremental baselines, dry-run estimates, and mirroring into the vault.

### CodeBoarding Architecture Driver [[Expand]](./CodeBoarding_Architecture_Driver.md)
The core of the architecture tier. Drives the external CodeBoarding generator to produce narrative component pages and Mermaid diagrams. It resolves provider credentials (ollama/openai/anthropic, rejecting unsupported ones), detects whether an incremental baseline exists, computes and prints dry-run duration estimates from a prior recorded rate, runs CodeBoarding in incremental or full mode, then cleans and mirrors the rendered Markdown into the vault's arch/ directory (pruning stale pages). It is the entry point that turns a repo into the top-level architecture view.

**Related Classes/Methods**:

- `scripts.repo.arch.ArchSummary`:552-562
- `scripts.repo.arch._provider_credentials`:201-226
- `scripts.repo.arch._has_baseline`:148-150

**Source Files:**

- `scripts/repo/arch.py`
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
  - `scripts.repo.arch.ArchSummary` (L552-L562) - Class
  - `scripts.repo.arch._plan_summary` (L565-L571) - Function
  - `scripts.repo.arch.generate` (L574-L632) - Function
- `scripts/repo/llm_wiki.py`
  - `scripts.repo.llm_wiki._ranked_neighbors` (L191-L193) - Function
  - `scripts.repo.llm_wiki.render_graph_context` (L196-L198) - Function
  - `scripts.repo.llm_wiki._truncation_marker` (L305-L307) - Function
  - `scripts.repo.llm_wiki._read_truncated` (L310-L315) - Function
  - `scripts.repo.llm_wiki.PageResult` (L324-L333) - Class
  - `scripts.repo.llm_wiki._generate_page` (L336-L360) - Function
  - `scripts.repo.llm_wiki.WriteOutcome` (L662-L669) - Class
  - `scripts.repo.llm_wiki._write_pages` (L672-L704) - Function
- `scripts/repo/validate.py`
  - `scripts.repo.validate.CheckKind` (L49-L56) - Class
  - `scripts.repo.validate.Problem` (L60-L66) - Class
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
- `scripts/shared/progress.py`
  - `scripts.shared.progress.format_duration` (L19-L28) - Function
  - `scripts.shared.progress.Progress` (L31-L66) - Class
  - `scripts.shared.progress.Progress.__init__` (L39-L43) - Method
  - `scripts.shared.progress.Progress.elapsed` (L46-L47) - Method
  - `scripts.shared.progress.Progress._eta` (L49-L53) - Method
  - `scripts.shared.progress.Progress.step` (L55-L63) - Method
  - `scripts.shared.progress.Progress.summary` (L65-L66) - Method

### Per-File Wiki Planning Engine
The incremental planning core of the per-file wiki tier. Given the dependency graph and the existing page set, it computes a PagePlan of what to do per page — regenerate (source changed), carry (source moved), keep (body-only edit, signature unchanged), or prune (stale) — using source hashes and signatures to avoid unnecessary LLM calls. It tracks PageState/PageCounts, applies the cheap (non-LLM) states, and produces the WikiSummary. This is the machine-facing tier that feeds the semantic index and the higher tiers.

**Related Classes/Methods**:

- `scripts.repo.llm_wiki.PagePlan`:426-439
- `scripts.repo.llm_wiki._plan_pages`:578-605
- `scripts.repo.llm_wiki._apply_cheap_states`:629-638
- `scripts.repo.llm_wiki._prune_stale_pages`:378-395
- `scripts.repo.llm_wiki.WikiSummary`:488-503

**Source Files:**

- `scripts/repo/llm_wiki.py`
  - `scripts.repo.llm_wiki.llm_wiki_dir` (L117-L119) - Function
  - `scripts.repo.llm_wiki.split_frontmatter` (L130-L160) - Function
  - `scripts.repo.llm_wiki.page_frontmatter` (L163-L169) - Function
  - `scripts.repo.llm_wiki.page_path_for` (L172-L184) - Function
  - `scripts.repo.llm_wiki._hash_bytes` (L187-L188) - Function
  - `scripts.repo.llm_wiki._context_hash` (L201-L207) - Function
  - `scripts.repo.llm_wiki.is_prose` (L295-L302) - Function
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
  - `scripts.repo.llm_wiki._warn_if_weak_model` (L707-L711) - Function
  - `scripts.repo.llm_wiki._report_plan` (L731-L739) - Function
  - `scripts.repo.llm_wiki.generate` (L742-L825) - Function
  - `scripts.repo.llm_wiki.read_pages` (L828-L852) - Function
- `scripts/repo/map_command.py`
  - `scripts.repo.map_command._file_purposes` (L70-L72) - Function
- `scripts/repo/validate.py`
  - `scripts.repo.validate.KnownFiles` (L70-L88) - Class
  - `scripts.repo.validate.KnownFiles.from_paths` (L84-L88) - Method
- `scripts/shared/model_size.py`
  - `scripts.shared.model_size.parse_param_billions` (L34-L41) - Function
  - `scripts.shared.model_size.is_weak_model` (L44-L49) - Function
  - `scripts.shared.model_size.weak_model_warning` (L52-L60) - Function

### Module Tier & Map Aggregation
The human-facing aggregation layer. It groups the per-file wiki pages into a small set of module notes (one per meaningful directory, with dependency edges and an INDEX hub) — the only documentation tier mirrored into the Obsidian vault — and generates the top-level overview. It also supplies the module and file purpose summaries that the Floorplan visual map consumes, and records arch-run timing for the next estimate. This tier converts hundreds of machine-facing pages into ~20–30 legible hubs and the visual map.

**Related Classes/Methods**:

- `scripts.repo.modules.ModuleSummary`:528-537
- `scripts.repo.llm_wiki._generate_overview`:363-375
- `scripts.repo.map_command._module_summaries`:58-67
- `scripts.repo.commands._arch_timing_record`:180-191
- `scripts.repo.modules._Tier`:541-549

**Source Files:**

- `scripts/repo/commands.py`
  - `scripts.repo.commands._arch_timing_record` (L180-L191) - Function
- `scripts/repo/llm_wiki.py`
  - `scripts.repo.llm_wiki.render_frontmatter` (L122-L127) - Function
  - `scripts.repo.llm_wiki._model_label` (L318-L320) - Function
  - `scripts.repo.llm_wiki._generate_overview` (L363-L375) - Function
  - `scripts.repo.llm_wiki._write_page` (L641-L658) - Function
  - `scripts.repo.llm_wiki._write_overview` (L714-L728) - Function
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
- `scripts/shared/utils.py`
  - `scripts.shared.utils.now_iso` (L32-L34) - Function
