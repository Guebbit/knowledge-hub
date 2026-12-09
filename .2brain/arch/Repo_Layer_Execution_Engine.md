---
tags:
  - 2brain
  - 2brain/arch
  - project/knowledge-hub
type: architecture
component: Repo_Layer_Execution_Engine
---

```mermaid
graph LR
    Module_Tier_Visual_Map_Builder["Module Tier & Visual Map Builder"]
    Layer_Execution_Orchestrator["Layer Execution Orchestrator"]
    CodeBoarding_Integration_Progress_Tracking["CodeBoarding Integration & Progress Tracking"]
    Module_Tier_Visual_Map_Builder -- "Consumes vault mirroring and repo-naming services" --> Layer_Execution_Orchestrator
    Module_Tier_Visual_Map_Builder -- "calls" --> CodeBoarding_Integration_Progress_Tracking
    Layer_Execution_Orchestrator -- "Dispatches module tier generation and map build as sequential pipeline stages" --> Module_Tier_Visual_Map_Builder
    Layer_Execution_Orchestrator -- "Dispatches arch generation and consumes ArchSummary for timing state" --> CodeBoarding_Integration_Progress_Tracking
    CodeBoarding_Integration_Progress_Tracking -- "Consumes vault mirroring services for arch output publication" --> Layer_Execution_Orchestrator
```

## Details

The execution engine that drives the repo intelligence chain (graph → wiki → arch → map). It resolves per-layer LLM targets, normalizes file scoping, invokes each layer's generator, folds results into the shared semantic index, mirrors human-facing pages into the vault, and reports run summaries. The arch layer integrates CodeBoarding (static analysis + LLM → Mermaid diagrams + component Markdown) with a deliberate swap seam for deprecation insurance. The wiki layer delegates to the page-generation core and then builds the module tier. The all command chains all four layers sequentially with per-layer error isolation.

### Module Tier & Visual Map Builder
The human-facing documentation tier and the interactive visual map. The module tier (modules.py) groups per-file wiki pages into directory-level notes (one note per meaningful directory, linked via the real dependency graph, capped at ~30 hubs for Obsidian legibility). It is written from already-generated per-file summaries (~25 LLM calls vs. ~900), uses a content-hash cache for idempotent re-runs, and is the only documentation tier mirrored into the vault. The visual map (map_command.py) is the final step of all: it verifies the pinned Floorplan checkout, converts the module tier into architecture.json + descriptions, invokes Floorplan's build to produce index.html, installs a local Mermaid copy for offline diagrams, and refreshes the start page. Together they form the 'readable output' half of the pipeline — the conceptual counterpart to the machine-tier per-file wiki.

**Related Classes/Methods**:

- `scripts.repo.modules.ModuleSummary`:528-537
- `scripts.repo.modules.generate`:667-725
- `scripts.repo.map_command._module_summaries`:58-67

**Source Files:**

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
- `scripts/shared/utils.py`
  - `scripts.shared.utils.now_iso` (L32-L34) - Function

### Layer Execution Orchestrator
The CLI entry point and the per-layer command orchestration that drives the entire repo intelligence chain. repo.py parses subcommands (graph, wiki, arch, map, all), resolves per-layer LLM targets from presets/env, and dispatches to the appropriate handler. commands.py implements run_wiki (generate per-file pages → build module tier → rebuild pinned index → mirror to vault → report), run_arch (invoke arch generator → rebuild index → mirror → report), and run_all (chain graph → wiki → arch → map with per-layer error isolation via _layer_errors). llm_wiki.py is the wiki page-generation core; graphify.py wraps the graphifyy dependency for the graph layer; vault.py provides shared mirroring logic (copy + prune Markdown into vault/Projects/<repo>/Generated/); summary.py accumulates labelled lines during the run and prints a single closing block. This group is the control plane — it decides what runs, in what order, with which target, and how failures are contained.

**Related Classes/Methods**:

- `scripts.repo.commands.run_wiki`:150-177
- `scripts.repo.commands.run_arch`:194-219
- `scripts.repo.vault.mirror_layer`:70-81
- `scripts.repo.summary.print_summary`:27-42

**Source Files:**

- `scripts/repo.py`
  - `scripts.repo._announce_run` (L96-L99) - Function
  - `scripts.repo._cmd_wiki` (L201-L220) - Function
  - `scripts.repo._cmd_arch` (L223-L232) - Function
- `scripts/repo/arch.py`
  - `scripts.repo.arch.arch_dir` (L138-L140) - Function
  - `scripts.repo.arch._rendered_pages` (L472-L477) - Function
  - `scripts.repo.arch._clean_page` (L486-L501) - Function
  - `scripts.repo.arch._page_frontmatter` (L504-L523) - Function
  - `scripts.repo.arch._mirror_pages` (L526-L548) - Function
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
- `scripts/repo/summary.py`
  - `scripts.repo.summary.record` (L22-L24) - Function
  - `scripts.repo.summary.print_summary` (L27-L42) - Function
- `scripts/repo/vault.py`
  - `scripts.repo.vault.repo_display_name` (L35-L42) - Function
  - `scripts.repo.vault.prune_markdown` (L45-L52) - Function
  - `scripts.repo.vault.mirror_markdown_tree` (L55-L67) - Function
  - `scripts.repo.vault.mirror_layer` (L70-L81) - Function

### CodeBoarding Integration & Progress Tracking
The CodeBoarding subprocess management and progress-reporting layer for the arch stage. It resolves provider credentials and environment variables for the CodeBoarding CLI, detects whether an incremental baseline exists (_has_baseline), selects incremental vs. full mode, invokes the codeboarding subprocess with live output streaming, parses step progress from CodeBoarding's own log lines, prints periodic 'N steps done · elapsed · ETA' lines, and handles the stale-baseline fallback (incremental → full retry). It also computes up-front duration estimates from prior run rates (_print_estimate, _estimated_seconds), validates provider compatibility (_provider_credentials), and produces the ArchSummary dataclass that the orchestrator uses for timing records and reporting. The deliberate swap seam is here: _run_codeboarding is the only place that knows CodeBoarding's CLI interface, so a future replacement only needs to produce Markdown in .codeboarding/.

**Related Classes/Methods**:

- `scripts.repo.arch.ArchSummary`:552-562
- `scripts.repo.arch._run_codeboarding`:436-469
- `scripts.repo.arch._provider_credentials`:201-226
- `scripts.repo.arch._print_step_progress`:400-406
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
  - `scripts.repo.arch.ArchSummary` (L552-L562) - Class
  - `scripts.repo.arch._plan_summary` (L565-L571) - Function
  - `scripts.repo.arch.generate` (L574-L632) - Function
- `scripts/shared/progress.py`
  - `scripts.shared.progress.format_duration` (L19-L28) - Function
  - `scripts.shared.progress.Progress` (L31-L66) - Class
  - `scripts.shared.progress.Progress.__init__` (L39-L43) - Method
  - `scripts.shared.progress.Progress.elapsed` (L46-L47) - Method
  - `scripts.shared.progress.Progress._eta` (L49-L53) - Method
  - `scripts.shared.progress.Progress.step` (L55-L63) - Method
  - `scripts.shared.progress.Progress.summary` (L65-L66) - Method
