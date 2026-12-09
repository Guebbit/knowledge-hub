---
tags:
  - 2brain
  - 2brain/arch
  - project/knowledge-hub
type: architecture
component: Command_Dispatch_Pipeline_Orchestration
---

```mermaid
graph LR
    Layer_Sequencing_Run_Orchestration["Layer Sequencing & Run Orchestration"]
    CLI_Entry_Target_Resolution_4_2_2_["CLI Entry & Target Resolution (4.2.2)"]
    Layer_Sequencing_Run_Orchestration -- "calls" --> CLI_Entry_Target_Resolution_4_2_2_
    CLI_Entry_Target_Resolution_4_2_2_ -- "Dispatches settled per-layer LLM targets and run options to drive the graph→wiki→arch sequence" --> Layer_Sequencing_Run_Orchestration
```

## Details

The entry point and sequencing logic for the whole pipeline. It parses CLI flags into RunOptions, resolves the LLM preset/target and AI-target, announces the run, and dispatches the all, graph, wiki, arch, reindex, and remember commands. _cmd_all settles each layer's credentials once and drives run_all (graph → wiki → arch), while _cmd_graph drives run_graph. This is the control plane that owns the pipeline order and per-layer target resolution.

### Layer Sequencing & Run Orchestration
The execution engine that the dispatch layer drives. It implements the ordered graph → wiki → arch sequence (run_all), the per-layer command bodies (wiki, arch, module-tier), the shared tail (folding results, mirroring into the vault, reporting), and the incremental/state bookkeeping that makes re-runs idempotent. It consumes the LayerTargets and RunOptions produced by the dispatch layer and coordinates the arch/wiki/graphify/state/summary modules to produce the canonical .2brain/ artifacts and vault mirrors.

**Related Classes/Methods**:

- `scripts.repo.commands.run_all`:250-286
- `scripts.repo.commands._run_module_tier`:79-97
- `scripts.repo.commands._mirror_to_vault`:100-114
- `scripts.repo.arch.mirror_to_vault`:635-637

**Source Files:**

- `scripts/repo/arch.py`
  - `scripts.repo.arch.arch_dir` (L138-L140) - Function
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
- `scripts/repo/state.py`
  - `scripts.repo.state.baseline_head` (L119-L126) - Function
- `scripts/repo/summary.py`
  - `scripts.repo.summary.record` (L22-L24) - Function
- `scripts/repo/vault.py`
  - `scripts.repo.vault.repo_display_name` (L35-L42) - Function
  - `scripts.repo.vault.prune_markdown` (L45-L52) - Function
  - `scripts.repo.vault.mirror_markdown_tree` (L55-L67) - Function
  - `scripts.repo.vault.mirror_layer` (L70-L81) - Function

### CLI Entry & Target Resolution (4.2.2)
The front door of the pipeline. It parses argparse flags into the shared RunOptions, resolves the per-layer LLM preset/target (via resolve_preset + preflight_credentials) and the AI integration target, announces the run (provider/model, AI target, vault), and dispatches each subcommand. _cmd_all settles each distinct target once through a settle closure and builds a LayerTargets bundle before delegating to run_all; _cmd_graph resolves a single target and drives run_graph. This is the control plane that owns pipeline order and per-layer target/credential resolution.

**Related Classes/Methods**:

- `scripts.repo._cmd_all`:114-142
- `scripts.repo._cmd_graph`:145-152
- `scripts.repo._run_options`:102-111
- `scripts.repo._target_for`:86-88
- `scripts.repo.commands.LayerTargets`:36-41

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
- `scripts/repo/commands.py`
  - `scripts.repo.commands.LayerTargets` (L36-L41) - Class
- `scripts/repo/options.py`
  - `scripts.repo.options.RunOptions` (L32-L40) - Class
  - `scripts.repo.options.resolve_mirror_vault` (L43-L58) - Function
  - `scripts.repo.options._prompt_ai_target` (L68-L85) - Function
  - `scripts.repo.options.resolve_ai_target` (L88-L102) - Function
- `scripts/repo/presets.py`
  - `scripts.repo.presets.resolve_preset` (L25-L33) - Function
- `scripts/repo/summary.py`
  - `scripts.repo.summary.print_summary` (L27-L42) - Function
- `scripts/repo/vault.py`
  - `scripts.repo.vault.vault_available` (L20-L32) - Function
