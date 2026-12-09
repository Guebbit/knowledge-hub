---
tags:
  - 2brain
  - 2brain/arch
  - project/knowledge-hub
type: architecture
component: Graph_Data_Model_Scope_Signature_Domain
---

```mermaid
graph LR
    Canonical_Graph_Domain_Model["Canonical Graph Domain Model"]
    Documentation_Scope_Resolver["Documentation Scope Resolver"]
    Canonical_Graph_Domain_Model -- "Co-consumed as complementary providers: graph supplies the file set, scope filters which files are documentable" --> Documentation_Scope_Resolver
```

## Details

The typed domain model over graphify's raw graph.json and the surrounding scoping/signature logic. graph_data.py normalizes heterogeneous node/edge shapes into frozen GraphNode/GraphEdge/Graph dataclasses via parse_graph/load_model, providing the canonical graph structure the rest of the pipeline consumes. scope.py applies gitignore-style include/exclude scoping, and signature.py computes content signatures used for incremental/staleness detection. This is the data-model foundation that decouples the pipeline from graphify's version-specific output format.

### Canonical Graph Domain Model
The typed, version-agnostic domain model over graphify's raw graph.json. It normalizes heterogeneous node/edge shapes (varying key names like source_file/path/file, source/from/src, edges/links/relations) into frozen GraphNode/GraphEdge/Graph dataclasses via parse_graph/load_model, and exposes stable accessors (node_id, node_path, edge_endpoints, raw_nodes, raw_edges). This is the canonical graph structure the rest of the pipeline consumes, isolating downstream stages from graphify's format churn. This group also carries the signature.py staleness/signature logic and the arch.py/llm_wiki.py/index.py consumers that sit on top of this model.

**Related Classes/Methods**:

- `scripts.repo.graph_data.Graph`:114-118
- `scripts.repo.graph_data.GraphNode`:91-101
- `scripts.repo.graph_data.GraphEdge`:105-110
- `scripts.repo.graph_data.parse_graph`:150-155
- `scripts.repo.graph_data.load_model`:158-161

**Source Files:**

- `scripts/repo/arch.py`
  - `scripts.repo.arch._count_candidate_files` (L159-L175) - Function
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
- `scripts/repo/index.py`
  - `scripts.repo.index._source_prose_files` (L253-L279) - Function
- `scripts/repo/llm_wiki.py`
  - `scripts.repo.llm_wiki._read_nodes` (L210-L227) - Function
  - `scripts.repo.llm_wiki._build_adjacency` (L230-L245) - Function
  - `scripts.repo.llm_wiki.load_graph` (L248-L258) - Function
  - `scripts.repo.llm_wiki.is_documentable` (L261-L292) - Function
  - `scripts.repo.llm_wiki._documentable_candidates` (L506-L516) - Function
  - `scripts.repo.llm_wiki.documentable_files` (L519-L529) - Function

### Documentation Scope Resolver
The gitignore-style include/exclude scoping layer that decides which files the pipeline is allowed to document. Backed by a hand-editable, version-controllable .2brainignore at the target repo root, it compiles [include]/[exclude] pattern sections into memoized pathspec matchers and evaluates them against repo-relative POSIX paths (include first, then exclude, exclude always wins). It is deliberately a documentation filter — it gates which files get wiki pages and reach the vault/Obsidian graph — while leaving graphify's dependency extraction complete so neighbor expansion and the module tier still see the real topology.

**Related Classes/Methods**:

- `scripts.repo.scope.Scope`:59-91
- `scripts.repo.scope.Scope.matches`:69-81
- `scripts.repo.scope._spec`:97-111
- `scripts.repo.scope.load`:143-162
- `scripts.repo.scope.resolve`:200-255

**Source Files:**

- `scripts/repo/scope.py`
  - `scripts.repo.scope.Scope` (L59-L91) - Class
  - `scripts.repo.scope.Scope.is_empty` (L66-L67) - Method
  - `scripts.repo.scope.Scope.matches` (L69-L81) - Method
  - `scripts.repo.scope.Scope.describe` (L83-L91) - Method
  - `scripts.repo.scope._spec` (L97-L111) - Function
  - `scripts.repo.scope._pattern_factory` (L114-L127) - Function
  - `scripts.repo.scope.scope_file` (L130-L131) - Function
  - `scripts.repo.scope._clean` (L134-L140) - Function
  - `scripts.repo.scope.load` (L143-L162) - Function
  - `scripts.repo.scope.save` (L165-L174) - Function
  - `scripts.repo.scope._split_patterns` (L177-L179) - Function
  - `scripts.repo.scope._prompt_patterns` (L182-L197) - Function
  - `scripts.repo.scope.resolve` (L200-L255) - Function
- `scripts/shared/cli.py`
  - `scripts.shared.cli.decide_can_prompt` (L26-L35) - Function
  - `scripts.shared.cli.can_prompt` (L38-L40) - Function
