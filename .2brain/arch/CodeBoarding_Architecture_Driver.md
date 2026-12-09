---
tags:
  - 2brain
  - 2brain/arch
  - project/knowledge-hub
type: architecture
component: CodeBoarding_Architecture_Driver
---

```mermaid
graph LR
    LLM_Wiki_Page_Generator_Validator["LLM Wiki Page Generator & Validator"]
    Architecture_Execution_Vault_Mirror["Architecture Execution & Vault Mirror"]
    Architecture_Execution_Vault_Mirror -- "calls" --> LLM_Wiki_Page_Generator_Validator
```

## Details

The core of the architecture tier. Drives the external CodeBoarding generator to produce narrative component pages and Mermaid diagrams. It resolves provider credentials (ollama/openai/anthropic, rejecting unsupported ones), detects whether an incremental baseline exists, computes and prints dry-run duration estimates from a prior recorded rate, runs CodeBoarding in incremental or full mode, then cleans and mirrors the rendered Markdown into the vault's arch/ directory (pruning stale pages). It is the entry point that turns a repo into the top-level architecture view.

### LLM Wiki Page Generator & Validator
The wiki tier of the pipeline. It loads the graphify dependency graph, expands the changed-file set to 2-hop graph neighbors, and generates one concise Markdown page per documentable source file (plus a top-level overview) into <repo>/<OUT_DIR>/llm-wiki/. Incrementality is the core design: unchanged source hashes are skipped, body-only edits (unchanged signature) cost no LLM call, and moved files are carried to their new path. Each generated page is validated against known facts (structure, symbol existence, relationships, empty sections) and, if flagged, corrected in a single bounded LLM round. This tier is machine-oriented and stays in-repo (never mirrored to the vault).

**Related Classes/Methods**:

- `scripts.repo.llm_wiki.PageResult`:324-333
- `scripts.repo.llm_wiki._generate_page`:336-360
- `scripts.repo.llm_wiki._write_pages`:672-704
- `scripts.repo.validate.Problem`:60-66

**Source Files:**

- `scripts/repo/llm_wiki.py`
  - `scripts.repo.llm_wiki._ranked_neighbors` (L191-L193) - Function
  - `scripts.repo.llm_wiki.render_graph_context` (L196-L198) - Function
  - `scripts.repo.llm_wiki._truncation_marker` (L305-L307) - Function
  - `scripts.repo.llm_wiki._read_truncated` (L310-L315) - Function
  - `scripts.repo.llm_wiki.PageResult` (L324-L333) - Class
  - `scripts.repo.llm_wiki._generate_page` (L336-L360) - Function
  - `scripts.repo.llm_wiki.WriteOutcome` (L662-L669) - Class
  - `scripts.repo.llm_wiki._write_pages` (L672-L704) - Function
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
- `scripts/shared/progress.py`
  - `scripts.shared.progress.format_duration` (L19-L28) - Function
  - `scripts.shared.progress.Progress` (L31-L66) - Class
  - `scripts.shared.progress.Progress.__init__` (L39-L43) - Method
  - `scripts.shared.progress.Progress.elapsed` (L46-L47) - Method
  - `scripts.shared.progress.Progress._eta` (L49-L53) - Method
  - `scripts.shared.progress.Progress.step` (L55-L63) - Method
  - `scripts.shared.progress.Progress.summary` (L65-L66) - Method

### Architecture Execution & Vault Mirror
The runtime execution layer of the architecture tier. It resolves provider credentials for the external CodeBoarding generator (mapping ollama/openai/anthropic to the env vars CodeBoarding expects, and rejecting unsupported providers such as claude-code with actionable text), detects whether an incremental baseline (baseline + fingerprint files) exists, and — in dry-run mode — computes and prints a duration estimate from a prior recorded rate (falling back to a conservative default). In a real run it executes CodeBoarding in incremental or full mode (with patched context-window and agent-timeout budgets), then cleans and mirrors the rendered Markdown into the vault's arch/ directory, pruning stale pages. It reports its outcome via the ArchSummary record.

**Related Classes/Methods**:

- `scripts.repo.arch.ArchSummary`:552-562
- `scripts.repo.arch._provider_credentials`:201-226
- `scripts.repo.arch._has_baseline`:148-150
- `scripts.repo.arch._estimated_seconds`:178-179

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
  - `scripts.repo.arch._rendered_pages` (L472-L477) - Function
  - `scripts.repo.arch.ArchSummary` (L552-L562) - Class
  - `scripts.repo.arch._plan_summary` (L565-L571) - Function
  - `scripts.repo.arch.generate` (L574-L632) - Function
