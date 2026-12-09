---
tags:
  - 2brain
  - 2brain/arch
  - project/knowledge-hub
type: architecture
component: Visual_Map_Graph_Query
---

```mermaid
graph LR
    Floorplan_Map_Rendering_Graph_Inspection["Floorplan Map Rendering & Graph Inspection"]
    Pipeline_Orchestration_LLM_Layer_Commands["Pipeline Orchestration & LLM Layer Commands"]
    Graph_Extraction_Community_Labeling["Graph Extraction & Community Labeling"]
    Browser_View_Rendering["Browser View Rendering"]
    Floorplan_Map_Rendering_Graph_Inspection -- "Triggers browser-view HTML rendering and Mermaid asset installation as the terminal step of the map build" --> Browser_View_Rendering
    Floorplan_Map_Rendering_Graph_Inspection -- "Reuses the shared git-plumbing helpers for Floorplan pinning" --> Pipeline_Orchestration_LLM_Layer_Commands
    Pipeline_Orchestration_LLM_Layer_Commands -- "Dispatches the map build as the final pipeline stage and routes the structure subcommand to graph query APIs" --> Floorplan_Map_Rendering_Graph_Inspection
    Pipeline_Orchestration_LLM_Layer_Commands -- "Orchestrates the graph-extraction stage of the pipeline" --> Graph_Extraction_Community_Labeling
    Pipeline_Orchestration_LLM_Layer_Commands -- "Sequences browser-view refresh in the full run_all pipeline and in standalone reindex runs" --> Browser_View_Rendering
    Graph_Extraction_Community_Labeling -- "Supplies the canonical graph artifact consumed by map rendering and structural queries" --> Floorplan_Map_Rendering_Graph_Inspection
    click Floorplan_Map_Rendering_Graph_Inspection href "./Floorplan_Map_Rendering_Graph_Inspection.md" "Details"
```

## Details

The visual-map and graph-inspection tier: fetches and runs the pinned Floorplan tool to render the interactive index.html map, and exposes the graph-side read commands (query, structure, labels) plus the brain file readers (audio/PDF) used to feed content.

### Floorplan Map Rendering & Graph Inspection [[Expand]](./Floorplan_Map_Rendering_Graph_Inspection.md)
The visual-map and graph-inspection tier. It fetches and runs the pinned Floorplan tool to render the interactive index.html map, exposes the graph-side read commands (query, structure, labels), and provides the brain file readers (audio/PDF) used to feed content. This is the primary flow-relevant component of the subsystem: it turns the canonical graph.json + module tier into a browsable map and answers structural questions without grepping.

**Related Classes/Methods**:

- `scripts.repo.map_command.run_map`:111-148
- `scripts.repo.graph_map.to_architecture`:144-166
- `scripts.repo.graph_query.resolve`:69-80

**Source Files:**

- `scripts/brain/readers.py`
  - `scripts.brain.readers._read_audio` (L35-L56) - Function
  - `scripts.brain.readers._read_pdf` (L59-L68) - Function
- `scripts/repo.py`
  - `scripts.repo._cmd_structure` (L181-L183) - Function
  - `scripts.repo._cmd_map` (L186-L188) - Function
- `scripts/repo/commands.py`
  - `scripts.repo.commands._normalize_target_files` (L53-L67) - Function
  - `scripts.repo.commands._resolve_only` (L70-L76) - Function
  - `scripts.repo.commands._run_map_step` (L228-L238) - Function
- `scripts/repo/floorplan.py`
  - `scripts.repo.floorplan._git_step` (L38-L43) - Function
  - `scripts.repo.floorplan._checkout_is_pinned` (L46-L52) - Function
  - `scripts.repo.floorplan._fetch_pinned` (L55-L71) - Function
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
- `scripts/repo/layers.py`
  - `scripts.repo.layers._load_structure_graph` (L219-L224) - Function
  - `scripts.repo.layers._structure_answer` (L227-L235) - Function
  - `scripts.repo.layers._check_structure_args` (L238-L244) - Function
  - `scripts.repo.layers.run_structure` (L247-L257) - Function
- `scripts/repo/map_command.py`
  - `scripts.repo.map_command._write_json` (L46-L49) - Function
  - `scripts.repo.map_command._code_files` (L52-L55) - Function
  - `scripts.repo.map_command._real_repo_name` (L75-L77) - Function
  - `scripts.repo.map_command._rename_scan_repo` (L80-L83) - Function
  - `scripts.repo.map_command._graph_or_error` (L86-L91) - Function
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
- `scripts/repo/options.py`
  - `scripts.repo.options._validated_ai_target` (L61-L65) - Function
- `scripts/shared/utils.py`
  - `scripts.shared.utils.UserError` (L11-L16) - Class

### Pipeline Orchestration & LLM Layer Commands
The command-dispatch and LLM-layer orchestration tier. It resolves what to do for the LLM layers (wiki/arch/all), runs the generators, folds results into the shared tail, and mirrors into the vault. It also owns the git plumbing (capture, in_repo, resolve_head), the stale-warning post-commit hook, and the incremental state/baseline logic that decides which files changed. This is the control plane that sequences the pipeline and decides incremental vs. full runs.

**Related Classes/Methods**:

- `scripts.repo._cmd_check`:155-157
- `scripts.repo._cmd_hook`:160-162
- `scripts.repo.git.capture`:13-21
- `scripts.repo.hook._hook_decision`:125-145

**Source Files:**

- `scripts/repo.py`
  - `scripts.repo._cmd_check` (L155-L157) - Function
  - `scripts.repo._cmd_hook` (L160-L162) - Function
- `scripts/repo/git.py`
  - `scripts.repo.git.capture` (L13-L21) - Function
  - `scripts.repo.git.output` (L24-L29) - Function
  - `scripts.repo.git.in_repo` (L32-L34) - Function
  - `scripts.repo.git.resolve_head` (L37-L41) - Function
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
  - `scripts.repo.layers.require_pipeline_artifacts` (L38-L44) - Function
  - `scripts.repo.layers.rebuild_at_head` (L156-L163) - Function
  - `scripts.repo.layers.run_graph` (L166-L175) - Function
  - `scripts.repo.layers.run_reindex` (L178-L187) - Function
  - `scripts.repo.layers.run_remember` (L190-L208) - Function
- `scripts/repo/state.py`
  - `scripts.repo.state.state_file` (L37-L39) - Function
  - `scripts.repo.state.resolve_threshold` (L42-L47) - Function
  - `scripts.repo.state.write_state` (L50-L78) - Function
  - `scripts.repo.state.load_state` (L81-L93) - Function
  - `scripts.repo.state.read_state` (L96-L104) - Function
  - `scripts.repo.state.refresh_state_layers` (L107-L116) - Function
  - `scripts.repo.state.arch_rate` (L129-L134) - Function
  - `scripts.repo.state.is_generated_path` (L137-L139) - Function
  - `scripts.repo.state.parse_porcelain_z` (L142-L158) - Function
  - `scripts.repo.state.changed_files_since` (L161-L174) - Function
  - `scripts.repo.state.check` (L177-L203) - Function

### Graph Extraction & Community Labeling
The graphify extraction runner and community-name stamping tier. It confines all knowledge of the pinned third-party graphify tool (command lines, env vars, backend mapping, heartbeat) in one module, and stamps graphify's community names from the .graphify_labels.json sidecar onto every node of graph.json so that structure, the map converter, and other readers all see consistent community names. This is the producer of the canonical graph artifact that the rest of the subsystem reads.

**Related Classes/Methods**:

- `scripts.repo.graphify._run_cluster_only`:145-173
- `scripts.repo.graphify._graphify_env`:107-128
- `scripts.repo.graph_labels.stamp_community_names`:123-137
- `scripts.repo.graph_labels.with_community_names`:96-111
- `scripts.repo.graph_labels.labels_cover`:91-93

**Source Files:**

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

### Browser View Rendering
Renders the human-read Markdown artifacts (overview, module notes, architecture, execution, graph report) into self-contained browser-ready HTML "view" copies under `<OUT_DIR>/view/` so Mermaid diagrams actually draw, and generates the root-level `2BRAIN.html` start page that links those browser copies — the secondary concern being the human-facing entry point that grows as pipeline layers are built.

**Related Classes/Methods**: _None_

**Source Files:**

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
- `scripts/repo/start_page.py`
  - `scripts.repo.start_page.Shortcut` (L30-L35) - Class
  - `scripts.repo.start_page._view` (L59-L61) - Function
  - `scripts.repo.start_page._candidates` (L64-L77) - Function
  - `scripts.repo.start_page.existing_shortcuts` (L80-L82) - Function
  - `scripts.repo.start_page._item` (L85-L91) - Function
  - `scripts.repo.start_page.render_start_page` (L94-L110) - Function
  - `scripts.repo.start_page.refresh_browser_files` (L113-L118) - Function
  - `scripts.repo.start_page.write_start_page` (L121-L126) - Function
