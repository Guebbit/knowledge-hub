---
tags:
  - 2brain
  - 2brain/arch
  - project/knowledge-hub
type: architecture
component: Third_Party_Patching_Middleware
---

```mermaid
graph LR
    Execution_Metadata_Extraction["Execution Metadata Extraction"]
    Execution_Report_Rendering["Execution Report Rendering"]
    CodeBoarding_Runtime_Patching_Middleware["CodeBoarding Runtime Patching & Middleware"]
    Execution_Report_Rendering -- "Data-pipeline consumption: rendering consumes the frozen ExecutionFacts dataclass produced by extraction" --> Execution_Metadata_Extraction
```

## Details

The runtime patching layer that installs middleware into the external codeboarding agent — enforcing a context budget, unique-name validation, and read-file behavior — to constrain and stabilize the LLM execution environment.

### Execution Metadata Extraction
Reads every execution-relevant metadata source in the target repository — package.json scripts, Makefile targets, pyproject.toml scripts (including Poetry/PoE), GitHub Actions workflows, migration directories and hint files, Docker Compose files (base + per-environment variants), and .env-example variables — and aggregates them into a single frozen ExecutionFacts dataclass. This is the 'read' half of the execution-knowledge pipeline; it performs no rendering or output.

**Related Classes/Methods**:

- `scripts.repo.execution.ExecutionFacts`:63-74
- `scripts.repo.execution._read_facts`:77-91
- `scripts.repo.execution._read_compose_files`:405-407
- `scripts.repo.execution._read_env_var_count`:435-443
- `scripts.repo.execution._discover_compose_files`:397-402

**Source Files:**

- `scripts/repo/execution.py`
  - `scripts.repo.execution.ExecutionFacts` (L63-L74) - Class
  - `scripts.repo.execution._read_facts` (L77-L91) - Function
  - `scripts.repo.execution._read_package_scripts` (L103-L114) - Function
  - `scripts.repo.execution._read_make_targets` (L117-L135) - Function
  - `scripts.repo.execution._poetry_scripts` (L138-L151) - Function
  - `scripts.repo.execution._poe_scripts` (L154-L164) - Function
  - `scripts.repo.execution._read_pyproject_scripts` (L167-L180) - Function
  - `scripts.repo.execution._normalize_poe_task` (L183-L198) - Function
  - `scripts.repo.execution._string_dict` (L201-L203) - Function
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

### Execution Report Rendering
Transforms the ExecutionFacts dataclass into a human- and LLM-readable Markdown document (EXECUTION.md). Handles command canonicalization (prioritizing test/build/dev over long lint:* variants), keyword-based script grouping, compose service rendering, migration path listing, and environment-variable sections. This is the 'write' half of the execution pipeline; it performs no file-system reads.

**Related Classes/Methods**:

- `scripts.repo.execution._render_markdown`:590-604
- `scripts.repo.execution._quick_commands`:477-495
- `scripts.repo.execution._render_compose`:510-522
- `scripts.repo.execution._canonical_commands`:450-463
- `scripts.repo.execution._render_scripts`:543-558

**Source Files:**

- `scripts/repo/execution.py`
  - `scripts.repo.execution.generate` (L94-L100) - Function
  - `scripts.repo.execution._matches_script_keyword` (L206-L209) - Function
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

### CodeBoarding Runtime Patching & Middleware
A runtime patching layer that locates the external CodeBoarding agent's site-packages, applies idempotent source-level patches (anchor-and-replace with compile verification), and installs three behavioral constraints: (1) a ContextBudgetMiddleware that monitors conversation token usage and truncates/skips tool results to stay within the model's context window; (2) unique-name enforcement at diagram save time to prevent LLM-generated name collisions; and (3) configurable readFile chunk size so small local models read in smaller pieces. The entry point main() orchestrates all patches in sequence.

**Related Classes/Methods**:

- `patches.codeboarding.apply.install_middleware`:268-277
- `patches.codeboarding.apply.patch_agent`:90-124
- `patches.codeboarding.context_budget.ContextBudgetMiddleware`:152-197
- `patches.codeboarding.apply.patch_read_file`:127-169
- `patches.codeboarding.apply.patch_unique_names_save`:172-196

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
