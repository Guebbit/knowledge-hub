---
tags:
  - 2brain
  - 2brain/arch
  - project/knowledge-hub
type: architecture
component: Repo_Inspection_Graph_Query_Commands
---

```mermaid
graph LR
    Graph_Data_Model_Command_Dispatch["Graph Data Model & Command Dispatch"]
    Git_State_Capture_Staleness_Hook["Git State Capture & Staleness Hook"]
    Structural_Graph_Query_Engine["Structural Graph Query Engine"]
    Graph_Data_Model_Command_Dispatch -- "Orchestrates state persistence and staleness validation" --> Git_State_Capture_Staleness_Hook
    Graph_Data_Model_Command_Dispatch -- "Delegates structural queries to pure engine" --> Structural_Graph_Query_Engine
    Git_State_Capture_Staleness_Hook -- "Runtime hook re-enters CLI dispatch via shell" --> Graph_Data_Model_Command_Dispatch
    Structural_Graph_Query_Engine -- "Consumes typed graph data model as read-only input" --> Graph_Data_Model_Command_Dispatch
    click Graph_Data_Model_Command_Dispatch href "./Graph_Data_Model_Command_Dispatch.md" "Details"
```

## Details

The read-only repo command surface (check, hook, query, structure) that captures git state, normalizes target files, and answers structural/graph questions by reading graph data, labels, and query results.

### Graph Data Model & Command Dispatch [[Expand]](./Graph_Data_Model_Command_Dispatch.md)
The foundational data layer and top-level command entry points for the read-only inspection surface. It defines the typed graph model (Graph, GraphNode, GraphEdge) that all structural queries operate over, integrates with the graphify third-party tool to produce that model, and hosts the CLI handlers (_cmd_query, _cmd_structure) that parse arguments and delegate to the query engine. It also includes the floorplan (pinned layout, git-step tracking) and the shared layers.py orchestration helpers that both the query and structure paths depend on.

**Related Classes/Methods**:

- `scripts.repo.graph_data.Graph`:114-118
- `scripts.repo.graph_data.GraphNode`:91-101
- `scripts.repo._cmd_query`:175-178
- `scripts.repo._cmd_structure`:181-183
- `scripts.repo.floorplan._fetch_pinned`:55-71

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
- `scripts/repo/layers.py`
  - `scripts.repo.layers._load_structure_graph` (L219-L224) - Function
  - `scripts.repo.layers._check_structure_args` (L238-L244) - Function
  - `scripts.repo.layers.run_structure` (L247-L257) - Function
  - `scripts.repo.layers._print_query_match` (L260-L265) - Function
  - `scripts.repo.layers.run_query` (L268-L285) - Function
- `scripts/repo/llm_wiki.py`
  - `scripts.repo.llm_wiki._read_nodes` (L210-L227) - Function
  - `scripts.repo.llm_wiki._build_adjacency` (L230-L245) - Function
  - `scripts.repo.llm_wiki.load_graph` (L248-L258) - Function
  - `scripts.repo.llm_wiki.documentable_files` (L519-L529) - Function
- `scripts/repo/map_command.py`
  - `scripts.repo.map_command._graph_or_error` (L86-L91) - Function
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

### Git State Capture & Staleness Hook
The git-facing layer that answers 'is the repo in a state where the graph is still valid?' and 'should we warn the user on commit?' It wraps the git CLI in a single capture/output convention (exit-code-as-answer), exposes in_repo and resolve_head for state resolution, and implements the full post-commit staleness hook lifecycle: classifying the hook target (git / husky / foreign), generating the POSIX-sh hook body, installing it without overwriting foreign hooks, and offering installation at end-of-run. The state.py module provides the threshold and state-file contract that both check and the hook body read.

**Related Classes/Methods**:

- `scripts.repo.git.capture`:13-21
- `scripts.repo.git.resolve_head`:37-41
- `scripts.repo.hook.hook_body`:29-67
- `scripts.repo.hook.hooks_target`:93-122
- `scripts.repo._cmd_check`:155-157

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
  - `scripts.repo.layers.rebuild_at_head` (L156-L163) - Function
  - `scripts.repo.layers.run_graph` (L166-L175) - Function
- `scripts/repo/state.py`
  - `scripts.repo.state.state_file` (L37-L39) - Function
  - `scripts.repo.state.resolve_threshold` (L42-L47) - Function
  - `scripts.repo.state.write_state` (L50-L78) - Function
  - `scripts.repo.state.load_state` (L81-L93) - Function
  - `scripts.repo.state.read_state` (L96-L104) - Function
  - `scripts.repo.state.refresh_state_layers` (L107-L116) - Function
  - `scripts.repo.state.baseline_head` (L119-L126) - Function
  - `scripts.repo.state.arch_rate` (L129-L134) - Function
  - `scripts.repo.state.is_generated_path` (L137-L139) - Function
  - `scripts.repo.state.parse_porcelain_z` (L142-L158) - Function
  - `scripts.repo.state.changed_files_since` (L161-L174) - Function
  - `scripts.repo.state.check` (L177-L203) - Function

### Structural Graph Query Engine
The pure, stdlib-only query engine that answers structural questions over a Graph instance: overview (community sizes, hub files), find (match a reference to nodes), show (neighbours of a node), and path (shortest directed/undirected path between two nodes). Every function is a pure function over Graph returning plain dicts (or a dict with an error key), so the CLI can serialize to JSON and tests can compare directly. The Resolution and PathStep dataclasses formalize the two core query results. This component has zero I/O and is deliberately stdlib-only so it runs on the host without the container, is trivially testable, and can be embedded in any agent context.

**Related Classes/Methods**:

- `scripts.repo.graph_query.Resolution`:32-39
- `scripts.repo.graph_query.PathStep`:43-49
- `scripts.repo.graph_query.resolve`:69-80
- `scripts.repo.graph_query._community_sizes`:106-113
- `scripts.repo.graph_query._boundary_edges`:173-185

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
