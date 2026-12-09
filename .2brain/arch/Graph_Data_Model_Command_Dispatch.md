---
tags:
  - 2brain
  - 2brain/arch
  - project/knowledge-hub
type: architecture
component: Graph_Data_Model_Command_Dispatch
---

```mermaid
graph LR
    CLI_Dispatch_Orchestration_Layer["CLI Dispatch & Orchestration Layer"]
    Typed_Graph_Data_Model["Typed Graph Data Model"]
    Graphify_Integration_Community_Labeling["Graphify Integration & Community Labeling"]
    CLI_Dispatch_Orchestration_Layer -- "Loads the immutable typed graph to dispatch structural queries (overview / find / show / path)" --> Typed_Graph_Data_Model
    Typed_Graph_Data_Model -- "calls" --> CLI_Dispatch_Orchestration_Layer
    Graphify_Integration_Community_Labeling -- "calls" --> CLI_Dispatch_Orchestration_Layer
    Graphify_Integration_Community_Labeling -- "Reads raw graph.json, applies community-name stamping, and atomically rewrites it" --> Typed_Graph_Data_Model
```

## Details

The foundational data layer and top-level command entry points for the read-only inspection surface. It defines the typed graph model (Graph, GraphNode, GraphEdge) that all structural queries operate over, integrates with the graphify third-party tool to produce that model, and hosts the CLI handlers (_cmd_query, _cmd_structure) that parse arguments and delegate to the query engine. It also includes the floorplan (pinned layout, git-step tracking) and the shared layers.py orchestration helpers that both the query and structure paths depend on.

### CLI Dispatch & Orchestration Layer
Top-level command entry points (_cmd_query, _cmd_structure) that parse CLI arguments, resolve target files, and delegate to the shared orchestration helpers in layers.py. Includes the floorplan module (pinned layout state, git-step tracking for incremental runs), the brain readers (audio/PDF ingestion for the vault path), and cross-cutting option/provider resolution. This is the front door of the read-only inspection surface: it owns argument validation, target-file normalization, and the decision of which query or structure path to execute.

**Related Classes/Methods**:

- `scripts.repo._cmd_query`:175-178
- `scripts.repo._cmd_structure`:181-183
- `scripts.repo.layers.run_query`:268-285
- `scripts.repo.floorplan._fetch_pinned`:55-71
- `scripts.repo.floorplan._git_step`:38-43

**Source Files:**

- `scripts/brain/readers.py`
  - `scripts.brain.readers._read_audio` (L35-L56) - Function
  - `scripts.brain.readers._read_pdf` (L59-L68) - Function
- `scripts/repo.py`
  - `scripts.repo._cmd_query` (L175-L178) - Function
  - `scripts.repo._cmd_structure` (L181-L183) - Function
- `scripts/repo/commands.py`
  - `scripts.repo.commands._normalize_target_files` (L53-L67) - Function
  - `scripts.repo.commands._resolve_only` (L70-L76) - Function
- `scripts/repo/floorplan.py`
  - `scripts.repo.floorplan._git_step` (L38-L43) - Function
  - `scripts.repo.floorplan._fetch_pinned` (L55-L71) - Function
- `scripts/repo/layers.py`
  - `scripts.repo.layers._load_structure_graph` (L219-L224) - Function
  - `scripts.repo.layers._check_structure_args` (L238-L244) - Function
  - `scripts.repo.layers.run_structure` (L247-L257) - Function
  - `scripts.repo.layers._print_query_match` (L260-L265) - Function
  - `scripts.repo.layers.run_query` (L268-L285) - Function
- `scripts/repo/options.py`
  - `scripts.repo.options._validated_ai_target` (L61-L65) - Function
- `scripts/shared/providers.py`
  - `scripts.shared.providers.LlmError` (L44-L45) - Class
  - `scripts.shared.providers.MissingCredential` (L48-L49) - Class
  - `scripts.shared.providers.credential_problem` (L85-L90) - Function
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
  - `scripts.shared.utils.UserError` (L11-L16) - Class

### Typed Graph Data Model
The foundational data layer: frozen dataclasses (Graph, GraphNode, GraphEdge) that give every structural query a stable, typed view over the raw graph.json produced by graphify. Includes the parsing pipeline (parse_graph, _parse_node, _parse_edge) that normalizes heterogeneous node/edge shapes into the canonical model, plus the file-loading entry point (load_model). Also hosts the LLM-wiki generation and map-command logic that consume this model to produce per-file machine-readable wiki entries and the top-level map artifact.

**Related Classes/Methods**:

- `scripts.repo.graph_data.Graph`:114-118
- `scripts.repo.graph_data.GraphNode`:91-101
- `scripts.repo.graph_data.parse_graph`:150-155
- `scripts.repo.graph_data.load_model`:158-161
- `scripts.repo.graph_data.GraphEdge`:105-110

**Source Files:**

- `scripts/repo/graph_data.py`
  - `scripts.repo.graph_data.read_graph_data` (L23-L31) - Function
  - `scripts.repo.graph_data.node_path` (L34-L50) - Function
  - `scripts.repo.graph_data.node_id` (L53-L63) - Function
  - `scripts.repo.graph_data.edge_endpoints` (L66-L75) - Function
  - `scripts.repo.graph_data.raw_edges` (L78-L81) - Function
  - `scripts.repo.graph_data.raw_nodes` (L84-L87) - Function
  - `scripts.repo.graph_data.GraphNode` (L91-L101) - Class
  - `scripts.repo.graph_data.GraphEdge` (L105-L110) - Class
  - `scripts.repo.graph_data.Graph` (L114-L118) - Class
  - `scripts.repo.graph_data._parse_node` (L121-L138) - Function
  - `scripts.repo.graph_data._parse_edge` (L141-L147) - Function
  - `scripts.repo.graph_data.parse_graph` (L150-L155) - Function
  - `scripts.repo.graph_data.load_model` (L158-L161) - Function
- `scripts/repo/llm_wiki.py`
  - `scripts.repo.llm_wiki._read_nodes` (L210-L227) - Function
  - `scripts.repo.llm_wiki._build_adjacency` (L230-L245) - Function
  - `scripts.repo.llm_wiki.load_graph` (L248-L258) - Function
  - `scripts.repo.llm_wiki.documentable_files` (L519-L529) - Function
- `scripts/repo/map_command.py`
  - `scripts.repo.map_command._graph_or_error` (L86-L91) - Function

### Graphify Integration & Community Labeling
Confines all coupling to the pinned third-party graphify tool: builds the subprocess command line, maps provider names to graphify backends, sets the GRAPHIFY_OUT environment, runs the extraction with a heartbeat thread, and decides whether the cluster-only pass is worth its cost. After graphify writes graph.json, the community-labeling module reads the .graphify_labels.json sidecar, validates that it covers every community id, and atomically stamps community_name onto every node so downstream readers (query, structure, map) see consistent names. This is the adapter boundary: if graphify's CLI changes, only this sub-component is affected.

**Related Classes/Methods**:

- `scripts.repo.graphify._graphify_env`:107-128
- `scripts.repo.graphify.run_with_heartbeat`:62-85
- `scripts.repo.graph_labels.stamp_community_names`:123-137
- `scripts.repo.graph_labels.Stamp`:49-53
- `scripts.repo.graph_labels.with_community_names`:96-111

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
