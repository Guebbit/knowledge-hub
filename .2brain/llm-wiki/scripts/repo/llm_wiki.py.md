---
source: scripts/repo/llm_wiki.py
source_sha256: 81a949d97e5d05a8d2a5f6d21e77b1a7567f388cd2c8f6a4ee12cf77f56c0093
context_sha256: 020ab499c708d51ecafeb2c80ec94d187d4e3bf07d79cf363d365daad62fa808
generated_at: 2026-12-09T00:10:58.903721+00:00
model: claude-code:claude-sonnet-5-5
---

# scripts/repo/llm_wiki.py

## Purpose
Generates the "living wiki" for a repository. It turns graphify's dependency graph into one Markdown page per documentable source file, plus a top-level overview page, under `<repo>/<config.LLM_WIKI_DIR>`. The pages are written for machines: the semantic index and the repo context file use them so an AI can answer a question without opening the file. Incrementality is the core design. The only inputs to the skip decision are content hashes, so unchanged pages cost no LLM call.

## Key elements
- **`llm_wiki_dir(repo_path)`** returns the output directory.
- **`page_path_for(rel_path)`** maps a source path to its page path by mirroring the tree and appending `.md` (for example `src/a.ts` becomes `src/a.ts` plus the `.md` suffix). The mapping is collision-free and invertible. It replaced an older scheme that flattened separators and could overwrite pages.
- **`render_frontmatter` / `split_frontmatter` / `page_frontmatter`** write and read a hand-rolled `key: value` header. It is not YAML. The allowed keys are `source`, `source_sha256`, `context_sha256`, `generated_at` and `model`. Parsing splits on the first colon only, so values like `ollama:qwen3:8b` survive. A block only counts as frontmatter if every line is a recognised key. A page that opens with a `---` horizontal rule is therefore treated as having no frontmatter and is regenerated once.
- **`load_graph(repo_path)`** reads `graph.json` through `read_graph_data`. It returns `(file set, undirected adjacency map)`. `_read_nodes` and `_build_adjacency` do the work. They resolve edge endpoints from node ids back to file paths and drop intra-file edges.
- **`_ranked_neighbors`, `render_graph_context`, `_context_hash`** build the neighbour block shown to the model (sorted, capped at 15) and hash exactly that rendered text. Line endings and trailing spaces are normalised first.
- **`is_documentable(repo, rel_path, scope)`** says whether a file gets a page. It must be in scope, not a generated artifact, and non-empty by content. The source is truncated here, so the remaining filters are not visible.
- **`_PAGE_PROMPT` / `_OVERVIEW_PROMPT`** are the LLM prompt templates for per-file pages and the overview.
- **Constants:**
  - `_MAX_CORRECTIONS = 1`
  - `_MAX_FILE_CHARS = 12000`
  - `_MAX_NEIGHBORS_IN_PROMPT = 15`
  - `_MAX_OVERVIEW_FILES = 60`
  - `_PROSE_SUFFIXES` (`.md`, `.markdown`, `.rst`, `.txt`)
- The file also imports `hashlib`, `dataclass`, `Enum` and `LlmTarget`/`call_llm`. These suggest plan and result types and a generation step further down, which the visible excerpt does not show.

## Relationships
- **`scripts/repo/graph_data.py`**: supplies `read_graph_data`, `raw_nodes`, `raw_edges`, `node_id`, `node_path` and `edge_endpoints` for parsing the graph.
- **`scripts/repo/scope.py`**: the `Scope` type filters which files are documentable.
- **`scripts/repo/validate.py`**: `validate_page`, `correction_prompt`, `format_problems` and the `CheckKind`, `KnownFiles` and `Problem` types check generated pages. They drive the single correction round.
- **`scripts/repo/vault.py`**: `repo_display_name` supplies the repository's display name.
- **`scripts/shared/config.py`**: provides `LLM_WIKI_DIR`, `GRAPH_JSON` and `GENERATED_DIR_PREFIXES`, which is used to exclude generated artifacts.
- **`scripts/shared/providers.py`**: `call_llm` and `LlmTarget` perform the model calls.
- **`scripts/shared/model_size.py`**: `weak_model_warning` warns when the chosen model is likely too small.
- **`scripts/shared/progress.py`**: `Progress` reports status.
- **`scripts/shared/utils.py`**: `now_iso` timestamps `generated_at`.
- **`scripts/repo/commands.py` and `github/workflows/ci.yml`**: they are graph neighbours. The excerpt shows no direct interaction, though `commands.py` is presumably the CLI entry point that invokes the wiki run.

## Notes
- **No git baseline.** Staleness is decided only by the source hash and the context hash. A git baseline is not used because `graph` advances it, so a later wiki run would wrongly see "nothing changed".
- **Only the rendered neighbour list is hashed.** A changed relationship refreshes a page, and an edge that is not rendered (beyond the cap of 15) does not.
- **Moved sources are carried, not regenerated.** A page whose source moved is carried to its new path.
- **Prose files are skipped.** Files with prose suffixes stay undocumented here, because a paraphrase of prose came out longer and less accurate than the original. `index.py` indexes them as themselves.
- **Empty files are skipped.** Emptiness is judged on content and deliberately not on size, so small but important files are still documented.
- **Per-file pages stay in the repo.** They are never mirrored into the vault. The human-facing tier is built on top of them by a separate module (see `docs/2brain-internals.md` §8).
- **Long sources are cut.** Source text over 12,000 characters is cut with a `[file continues: ...]` marker. The prompt forbids the model from mentioning it or guessing what lies beyond it.
- **Unknown frontmatter keys mean a stale page.** Pages are never hand-edited, so an unknown key signals a page from an older version, not content to preserve.
