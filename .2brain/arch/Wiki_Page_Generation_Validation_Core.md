---
tags:
  - 2brain
  - 2brain/arch
  - project/knowledge-hub
type: architecture
component: Wiki_Page_Generation_Validation_Core
---

```mermaid
graph LR
    Page_Planning_LLM_Generation_Engine["Page Planning & LLM Generation Engine"]
    Wiki_Orchestration_State_Classification["Wiki Orchestration & State Classification"]
    Page_Lifecycle_Output_I_O["Page Lifecycle & Output I/O"]
    Page_Planning_LLM_Generation_Engine -- "Resolves page paths and reads source/existing-page content via I/O utilities" --> Page_Lifecycle_Output_I_O
    Wiki_Orchestration_State_Classification -- "Orchestrates planning and per-page LLM generation dispatch" --> Page_Planning_LLM_Generation_Engine
    Wiki_Orchestration_State_Classification -- "Dispatches all page I/O operations (cheap-state resolution, write, prune, overview)" --> Page_Lifecycle_Output_I_O
```

## Details

The per-file wiki page generation engine with incremental state management. On every run it plans all documentable files (hashing only, no LLM), then classifies each page into a PageState (skip / regenerate / carry) based on source SHA-256 and graph-context SHA-256. Pages that need regeneration are sent to the LLM with a structured prompt (purpose, key elements, relationships, notes), validated against the repo's known file list and symbol inventory, and given one correction round if validation fails. The _apply_cheap_states path handles skip/carry decisions without any LLM call. model_size.py provides a weak_model_warning that adjusts expectations when a small local model is selected.

### Page Planning & LLM Generation Engine
The per-page generation pipeline that begins with _plan_pages / _plan_one, which walks the documentable file set and computes SHA-256 hashes of both source content and graph context to build a PagePlan for every file. classify_page compares current hashes against previously stored hashes to assign each page a PageState. Pages marked for regeneration enter _generate_page, which assembles a structured LLM prompt, invokes the model, and captures a PageResult. The raw output is passed through validate_page which checks the generated content against the repo's known file list and symbol inventory; on failure, one correction round is issued. This component is the thinking core of the subsystem — every LLM call and every validation decision flows through it.

**Related Classes/Methods**:

- `scripts.repo.llm_wiki._plan_pages`:578-605
- `scripts.repo.llm_wiki._generate_page`:336-360
- `scripts.repo.llm_wiki.classify_page`:408-422
- `scripts.repo.llm_wiki._context_hash`:201-207
- `scripts.repo.validate.validate_page`:248-262

**Source Files:**

- `scripts/repo/llm_wiki.py`
  - `scripts.repo.llm_wiki.page_frontmatter` (L163-L169) - Function
  - `scripts.repo.llm_wiki._hash_bytes` (L187-L188) - Function
  - `scripts.repo.llm_wiki._ranked_neighbors` (L191-L193) - Function
  - `scripts.repo.llm_wiki.render_graph_context` (L196-L198) - Function
  - `scripts.repo.llm_wiki._context_hash` (L201-L207) - Function
  - `scripts.repo.llm_wiki.PageResult` (L324-L333) - Class
  - `scripts.repo.llm_wiki._generate_page` (L336-L360) - Function
  - `scripts.repo.llm_wiki.classify_page` (L408-L422) - Function
  - `scripts.repo.llm_wiki.PagePlan` (L426-L439) - Class
  - `scripts.repo.llm_wiki._pages_by_hash` (L532-L539) - Function
  - `scripts.repo.llm_wiki._rename_origin` (L542-L559) - Function
  - `scripts.repo.llm_wiki._plan_one` (L562-L575) - Function
  - `scripts.repo.llm_wiki._plan_pages` (L578-L605) - Function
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

### Wiki Orchestration & State Classification
The top-level orchestration and state-management layer. generate() is the public entry point that coordinates the full run: it calls the planning engine, tallies results into PageCounts, dispatches pages to either the cheap-state path or the generation path, and finally invokes _write_pages to persist results. PageState (an enum: skip / regenerate / carry) is the central classification type that drives all routing decisions. _report_plan produces the human-readable summary shown to the user. The model-size axis is handled here: _warn_if_weak_model consults is_weak_model / parse_param_billions from shared/model_size.py to adjust prompt expectations and warn the operator when a small local model is selected. KnownFiles (validate.py) provides the validation context that the generation engine consumes. This component is the control plane — it decides what to do and how much to trust the model, but delegates the actual generation and I/O to the other sub-components.

**Related Classes/Methods**:

- `scripts.repo.llm_wiki.generate`:742-825
- `scripts.repo.llm_wiki._write_pages`:672-704
- `scripts.shared.model_size.is_weak_model`:44-49
- `scripts.repo.validate.KnownFiles`:70-88

**Source Files:**

- `scripts/repo/llm_wiki.py`
  - `scripts.repo.llm_wiki.PageState` (L398-L405) - Class
  - `scripts.repo.llm_wiki.PagePlan.needs_llm` (L437-L439) - Method
  - `scripts.repo.llm_wiki.PageCounts` (L443-L472) - Class
  - `scripts.repo.llm_wiki.PageCounts.render` (L458-L464) - Method
  - `scripts.repo.llm_wiki.PageCounts.render_checks` (L466-L472) - Method
  - `scripts.repo.llm_wiki.count_states` (L475-L484) - Function
  - `scripts.repo.llm_wiki.WikiSummary` (L488-L503) - Class
  - `scripts.repo.llm_wiki.WriteOutcome` (L662-L669) - Class
  - `scripts.repo.llm_wiki._write_pages` (L672-L704) - Function
  - `scripts.repo.llm_wiki._warn_if_weak_model` (L707-L711) - Function
  - `scripts.repo.llm_wiki._report_plan` (L731-L739) - Function
  - `scripts.repo.llm_wiki.generate` (L742-L825) - Function
- `scripts/repo/validate.py`
  - `scripts.repo.validate.KnownFiles` (L70-L88) - Class
  - `scripts.repo.validate.KnownFiles.from_paths` (L84-L88) - Method
- `scripts/shared/model_size.py`
  - `scripts.shared.model_size.parse_param_billions` (L34-L41) - Function
  - `scripts.shared.model_size.is_weak_model` (L44-L49) - Function
  - `scripts.shared.model_size.weak_model_warning` (L52-L60) - Function

### Page Lifecycle & Output I/O
Owns the physical page lifecycle on disk. _apply_cheap_states handles the zero-LLM path: for pages classified as skip or carry, it either leaves the existing file untouched or copies the prior content forward with an updated timestamp — no model call is made. _write_page persists newly generated or regenerated pages into the wiki directory, applying truncation markers for size-bounded reads and is_prose to distinguish prose from code blocks. _prune_stale_pages removes wiki pages whose source files no longer exist in the repo, keeping the output directory in sync. Finally, _generate_overview and _write_overview produce the consolidated top-level overview page that summarizes all module-tier notes, with _model_label recording which model produced the content. This component is the hands of the subsystem — every byte that lands in or is removed from the Obsidian-mirrored wiki directory passes through it.

**Related Classes/Methods**:

- `scripts.repo.llm_wiki._apply_cheap_states`:629-638
- `scripts.repo.llm_wiki._write_page`:641-658
- `scripts.repo.llm_wiki._prune_stale_pages`:378-395
- `scripts.repo.llm_wiki._generate_overview`:363-375
- `scripts.repo.llm_wiki.llm_wiki_dir`:117-119

**Source Files:**

- `scripts/repo/llm_wiki.py`
  - `scripts.repo.llm_wiki.llm_wiki_dir` (L117-L119) - Function
  - `scripts.repo.llm_wiki.render_frontmatter` (L122-L127) - Function
  - `scripts.repo.llm_wiki.split_frontmatter` (L130-L160) - Function
  - `scripts.repo.llm_wiki.page_path_for` (L172-L184) - Function
  - `scripts.repo.llm_wiki.is_prose` (L295-L302) - Function
  - `scripts.repo.llm_wiki._truncation_marker` (L305-L307) - Function
  - `scripts.repo.llm_wiki._read_truncated` (L310-L315) - Function
  - `scripts.repo.llm_wiki._model_label` (L318-L320) - Function
  - `scripts.repo.llm_wiki._generate_overview` (L363-L375) - Function
  - `scripts.repo.llm_wiki._prune_stale_pages` (L378-L395) - Function
  - `scripts.repo.llm_wiki._stamp` (L608-L614) - Function
  - `scripts.repo.llm_wiki._carry_page` (L617-L626) - Function
  - `scripts.repo.llm_wiki._apply_cheap_states` (L629-L638) - Function
  - `scripts.repo.llm_wiki._write_page` (L641-L658) - Function
  - `scripts.repo.llm_wiki._write_overview` (L714-L728) - Function
  - `scripts.repo.llm_wiki.read_pages` (L828-L852) - Function
