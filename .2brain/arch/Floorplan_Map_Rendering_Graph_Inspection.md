---
tags:
  - 2brain
  - 2brain/arch
  - project/knowledge-hub
type: architecture
component: Floorplan_Map_Rendering_Graph_Inspection
---

```mermaid
graph LR
    Floorplan_Map_Rendering_Architecture_Projection["Floorplan Map Rendering & Architecture Projection"]
    Graph_Inspection_Structural_Query["Graph Inspection & Structural Query"]
    Floorplan_Provisioning_Brain_Content_Readers["Floorplan Provisioning & Brain Content Readers"]
    Floorplan_Map_Rendering_Architecture_Projection -- "Shares the canonical Graph artifact (config.GRAPH_JSON / graphify.Graph) as a peer consumer" --> Graph_Inspection_Structural_Query
    Floorplan_Map_Rendering_Architecture_Projection -- "Executes the pinned Floorplan tool via Node subprocess (integrity-gated fetch)" --> Floorplan_Provisioning_Brain_Content_Readers
    Floorplan_Provisioning_Brain_Content_Readers -- "calls" --> Graph_Inspection_Structural_Query
```

## Details

The visual-map and graph-inspection tier. It fetches and runs the pinned Floorplan tool to render the interactive index.html map, exposes the graph-side read commands (query, structure, labels), and provides the brain file readers (audio/PDF) used to feed content. This is the primary flow-relevant component of the subsystem: it turns the canonical graph.json + module tier into a browsable map and answers structural questions without grepping.

### Floorplan Map Rendering & Architecture Projection
The core map-building flow. It orchestrates the map command end-to-end: runs Floorplan's scan/build scripts, selects the module tier, and projects the canonical graph into the architecture.json document (kept modules as nodes, de-duplicated call edges) plus a per-file descriptions file, ultimately producing the browsable index.html. This is the primary flow-relevant component that turns graph + module tier into a visual map.

**Related Classes/Methods**:

- `scripts.repo.map_command.run_map`:111-148
- `scripts.repo.graph_map.to_architecture`:144-166
- `scripts.repo.graph_map._file_edges`:130-141
- `scripts.repo.floorplan.run_script`:92-108
- `scripts.repo.modules.select_modules`:255-274

**Source Files:**

- `scripts/repo.py`
  - `scripts.repo._cmd_map` (L186-L188) - Function
- `scripts/repo/commands.py`
  - `scripts.repo.commands._run_map_step` (L228-L238) - Function
- `scripts/repo/floorplan.py`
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

### Graph Inspection & Structural Query
The graph-side read tier. It resolves references (by node id, file path, or label) and answers structural questions — boundary edges crossing a group's border, community membership/sizes, file degrees, and match scoring — powering the query and structure commands. This lets users inspect the canonical graph and understand component boundaries without grepping the source tree.

**Related Classes/Methods**:

- `scripts.repo.graph_query.resolve`:69-80
- `scripts.repo.graph_query._boundary_edges`:173-185
- `scripts.repo.graph_query._community_of`:188-191
- `scripts.repo.graph_query._community_sizes`:106-113

**Source Files:**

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
  - `scripts.repo.layers._structure_answer` (L227-L235) - Function

### Floorplan Provisioning & Brain Content Readers
The provisioning and content-ingestion support tier. It fetches and pins the Floorplan tool (network fetch of a fixed SHA into a clean cache, discarding tampered checkouts), exposes the map fetch / structure command entry points and target-file normalization, and provides the brain file readers (audio via speech-to-text, PDF) used to feed content into the pipeline. This is the resilience/adapter boundary around the pinned third-party tool plus the content-source readers.

**Related Classes/Methods**:

- `scripts.repo.floorplan._fetch_pinned`:55-71
- `scripts.repo.floorplan._checkout_is_pinned`:46-52
- `scripts.brain.readers._read_audio`:35-56
- `scripts.brain.readers._read_pdf`:59-68
- `scripts.repo.commands._normalize_target_files`:53-67

**Source Files:**

- `scripts/brain/readers.py`
  - `scripts.brain.readers._read_audio` (L35-L56) - Function
  - `scripts.brain.readers._read_pdf` (L59-L68) - Function
- `scripts/repo.py`
  - `scripts.repo._cmd_structure` (L181-L183) - Function
- `scripts/repo/commands.py`
  - `scripts.repo.commands._normalize_target_files` (L53-L67) - Function
  - `scripts.repo.commands._resolve_only` (L70-L76) - Function
- `scripts/repo/floorplan.py`
  - `scripts.repo.floorplan._git_step` (L38-L43) - Function
  - `scripts.repo.floorplan._checkout_is_pinned` (L46-L52) - Function
  - `scripts.repo.floorplan._fetch_pinned` (L55-L71) - Function
  - `scripts.repo.floorplan.checkout_dir` (L74-L76) - Function
  - `scripts.repo.floorplan.pinned_scripts` (L79-L89) - Function
- `scripts/repo/layers.py`
  - `scripts.repo.layers._load_structure_graph` (L219-L224) - Function
  - `scripts.repo.layers._check_structure_args` (L238-L244) - Function
  - `scripts.repo.layers.run_structure` (L247-L257) - Function
- `scripts/repo/options.py`
  - `scripts.repo.options._validated_ai_target` (L61-L65) - Function
- `scripts/shared/utils.py`
  - `scripts.shared.utils.UserError` (L11-L16) - Class
