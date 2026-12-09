---
tags:
  - 2brain
  - 2brain/arch
  - project/knowledge-hub
type: architecture
component: CodeBoarding_Patches
---

```mermaid
graph LR
    Execution_Facts_Extraction["Execution Facts Extraction"]
    Execution_Report_Rendering["Execution Report Rendering"]
    CodeBoarding_Build_Time_Patch_Engine["CodeBoarding Build-Time Patch Engine"]
    Execution_Report_Rendering -- "Consumes frozen ExecutionFacts dataclass for markdown rendering" --> Execution_Facts_Extraction
```

## Details

Build-time resilience layer: applies exact-text patches to the vendored CodeBoarding package (agent timeout, context-budget middleware, read-file chunking, unique-name enforcement) so the pinned third-party tool behaves deterministically and fails loudly if its anchors change.

### Execution Facts Extraction
Reads every metadata source in a target repository — package.json scripts, Makefile targets, pyproject.toml (project/poetry/poe scripts), GitHub Actions workflows, migration directories and hint files, Docker Compose files (base + per-environment variants), and .env-example — and assembles them into a single frozen ExecutionFacts dataclass. This is the 'read' half of the execution-knowledge pipeline: it performs no rendering, only structured extraction and normalization (e.g., flattening poe tasks to shell commands, discovering compose services, counting env vars).

**Related Classes/Methods**:

- `scripts.repo.execution.ExecutionFacts`:63-74
- `scripts.repo.execution._read_facts`:77-91
- `scripts.repo.execution._ComposeReader`:324-385
- `scripts.repo.execution._discover_compose_files`:397-402
- `scripts.repo.execution._normalize_poe_task`:183-198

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
Transforms the ExecutionFacts dataclass into the final EXECUTION.md markdown document. Responsible for all presentation logic: selecting and ordering 'quick commands' (canonical names prioritized, keyword-matched scripts, capped at 20), rendering per-section markdown (scripts table, compose services, migrations, environment variables), and assembling the complete document. This is the 'write' half of the execution-knowledge pipeline — it consumes the structured facts and produces the human/AI-readable artifact.

**Related Classes/Methods**:

- `scripts.repo.execution._render_markdown`:590-604
- `scripts.repo.execution._quick_commands`:477-495
- `scripts.repo.execution._render_compose`:510-522
- `scripts.repo.execution._render_scripts`:543-558
- `scripts.repo.execution._canonical_commands`:450-463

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

### CodeBoarding Build-Time Patch Engine
The build-time resilience layer that makes the pinned CodeBoarding package behave deterministically. At Docker image build time, main() locates CodeBoarding's site-packages, installs two auxiliary modules (context_budget.py → codeboarding_context_budget, unique_names.py → codeboarding_unique_names), then applies five exact-text patches: (1) agent timeout from env vars, (2) context-budget middleware wired into create_agent(), (3) read-file chunk size from env, (4) unique-name enforcement in finalize_for_save, (5) a name-collision validator in the details-agent repair loop. Every patch uses the _patch primitive which requires its anchor to appear exactly once — if CodeBoarding's source drifts, the build fails immediately with a diagnostic message.

**Related Classes/Methods**:

- `patches.codeboarding.apply.main`:280-288
- `patches.codeboarding.apply._patch`:70-87
- `patches.codeboarding.context_budget.ContextBudgetMiddleware`:152-197
- `patches.codeboarding.apply.patch_agent`:90-124
- `patches.codeboarding.unique_names.enforce_unique_names`:99-110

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
- `patches/graphify/apply.py`
  - `patches.graphify.apply._site_packages` (L115-L117) - Function
  - `patches.graphify.apply._patch` (L120-L136) - Function
  - `patches.graphify.apply.main` (L139-L142) - Function
