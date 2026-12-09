---
source: tests/test_generate_layers.py
source_sha256: 43c14375f527895166edbe723b4e6830caa575d6ac81b706de16d95c084c7af8
context_sha256: 15f40879b5ff0c1a7b3b4b4f93a7587e8a36edbeba0e12594e5a98628ac6dfa9
generated_at: 2026-12-09T00:16:55.409702+00:00
model: claude-code:claude-sonnet-5-5
---

# tests/test_generate_layers.py

## Purpose
Characterization tests for the two wiki generators, `llm_wiki.generate` and `modules.generate`. With the LLM stubbed, they pin what the generators write, skip and prune. The point is to let the generators' internals be restructured, and the provider/model threaded through explicitly, without changing behaviour.

## Key elements
- `_TARGET` — a fixed `LlmTarget("test", "model-a")` passed to every `generate` call.
- `FakeLlm` — a stand-in for `call_llm`. It records every prompt in `.prompts` and returns `(text, target)`. If a prompt matches the "wiki page for the file" pattern, it returns a page that passes validation (Purpose, Key elements and Relationships sections). Otherwise it returns `"A body.\n"`. Passing `reply=` forces a fixed reply, for example to test failed validation.
- `_make_repo` / `wiki_repo` fixture — a tmp repo with `a.ts`, `b.ts` and `c.ts`, plus a `graph.json` (at `config.GRAPH_JSON`). In the graph, a and b are linked and c stands alone.
- `_generate(repo, fake, monkeypatch, **kwargs)` — patches `llm_wiki.call_llm` with the fake and calls `llm_wiki.generate`.
- `TestTheHashDecidesFreshness` — covers the source hash as the only freshness test:
  - An untouched file makes no LLM call.
  - Any edit, whether to the body or to a definition, rewrites exactly that page.
  - The summary line is printed.
- `TestStaleHashRegeneratesWithoutGit` — runs in a bare tmp dir with no git baseline. It covers:
  - stale, fresh and missing pages;
  - a first run planning every page;
  - `plan_only`;
  - `only=`;
  - a page that keeps failing validation not being stamped with `source_sha256`/`context_sha256`, so it is retried on the next run.
- `TestNeighbourContextDecidesFreshness` — covers the hash of the rendered neighbour block:
  - A changed relationship makes a page stale (`counts.stale_context`).
  - A reversed or rewritten edge that means the same thing stays fresh.
  - A body edit in a neighbour does not refresh this page.
  - A page with no `context_sha256` is regenerated once.
  - The plan output names `[stale_context]`.
- `TestRenameCarriesThePage` — covers `counts.renamed`:
  - A moved file keeps its page, with no page LLM call (only the overview call).
  - A rename that changes the neighbours is regenerated instead.
  - A copy is not a rename, and the original page stays.
- `TestLlmWikiGenerate` — covers the basics:
  - A missing graph raises `FileNotFoundError`.
  - A full run writes one page per file plus an overview page: 4 prompts, `page_count == 3`, and `candidates`.
  - Page frontmatter records the source hash and model. The visible content stops partway through this test.

## Relationships
- Imports `llm_wiki` and `modules` from `repo` (`scripts/repo.py`). `llm_wiki` is the generator under test, and its `call_llm`, `generate`, `page_frontmatter`, `split_frontmatter` and `render_frontmatter` are used directly.
- Imports `LlmTarget` from `scripts/shared/providers.py` to build the target passed to `generate` and returned by the fake.

## Notes
- The fake is patched on `llm_wiki.call_llm`, so tests depend on that module-level name.
- Tests deliberately use no git. Freshness comes only from the stored hashes.
- Tests also import `config` from `shared` for `GRAPH_JSON` and `LLM_WIKI_DIR`.
- Summary fields used in assertions include `written`, `planned`, `candidates`, `page_count` and `counts` (`renamed`, `stale_context`, `stale_source`).
