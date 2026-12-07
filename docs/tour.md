# After a 2brain run — a 10-minute tour

You ran `2brain <repo>`. Now there is a `.2brain/` folder and a map. What is in them, and what do you do with them?

**About the examples.** Everything below was captured from a real run on **this repo** (knowledge-hub), not mocked up. Terminal outputs are what the commands printed; long ones are **trimmed**, and the image says so.

Want only the highlights? See the [quick look](after-use.md).

---

## What a bare `2brain <repo>` runs

| Step | What it builds | Needs an LLM? |
|---|---|---|
| `graph` | graph, execution facts, memory, index, context file, editor bridge | partly (semantic pass) |
| `wiki` | per-file pages + module notes | yes |
| `arch` | component pages + diagrams | yes |
| `map` | the visual map (Floorplan) | no |

`map` is **the last step of `all`**. Skip it with `2brain <repo> --no-map`. Build only the map with `2brain map <repo>` (needs `graph` to have run once; about 1 s).

If the map step fails, every other artifact is kept and you get a warning naming the step. Why the map is a separate step: it runs someone else's code, pinned, offline and read-only. See [graph-map.md](graph-map.md).

---

## The 60-second version

| I want to… | Open or run |
|---|---|
| see every shortcut in one place | `2BRAIN.html` in the repo root (rewritten by every run; notes open as `.html` in `.2brain/view/`) |
| see the app as boxes | `.2brain/map/index.html` |
| get oriented | `.2brain/llm-wiki/OVERVIEW.md` |
| see the module map | `.2brain/modules/<repo>_INDEX.md` |
| see how parts talk | `.2brain/arch/overview.md` |
| know how to run / test it | `.2brain/EXECUTION.md` |
| ask a question in words | `2brain query <repo> "question"` |
| ask "how does A reach B?" | `2brain structure <repo> path A B` |
| explore the graph by hand | `.2brain/graphify-out/graph.html` |
| check if it is out of date | `2brain check <repo>` |

---

## 1. The visual map — `.2brain/map/index.html`

Open it straight from disk (`file://…`). No server needed. It prints the exact URL when it finishes.

![The map overview: three module boxes, a side panel, a Start-here tour](images/map-overview.png)

- **Boxes** are modules (directories): file count and a one-line summary.
- **Lines** between boxes are real imports. A thicker line means more of them.
- **Side panel**: file/line counts, the systems list, a **Health** is a quick automatic check (leaked secrets, open endpoints, leftover files). It is a hint, not a security audit. Each item has **Show on map**.

![The Health panel](images/map-health.png)

**Search** (`/`) finds modules, files and routes by name, description or path.

![The search palette](images/map-search.png)

Things that look odd but are expected:

- *"N files still use generated names"*: those files have no wiki description yet. The number shrinks once `wiki` pages exist.
- *"Asking is unavailable"*: the Ask bar needs Claude Code or Codex. We do not run it.
- Boxes are typed `library` or `test` only. 2brain does not guess `service` or `ui` without an LLM.

---

## 2. The graph explorer — `.2brain/graphify-out/graph.html`

![Graphify's interactive graph: dots are code, colours are communities](images/graph-communities.png)

- Every dot is a function, class or file. Lines are relations (imports, calls, …).
- Colours are **communities**: groups that are tightly connected. The list on the right names them.
- Search for a node, click a dot to inspect it, untick communities to declutter.

This is the raw material. Everything else is built from it.

---

## 3. Ask in words — `2brain query`

![2brain query returning ranked artifacts and sources](images/cli-query.png)

- TF-IDF search over wiki pages, module notes, arch pages and your remembered facts.
- Runs on the host. No container, no model.
- Returns a **path you can open**, with a score.

---

## 4. Ask about structure — `2brain structure`

Words are fuzzy. Structure is exact. Output is JSON (add `--pretty` for humans).

| Command | Answers |
|---|---|
| `structure <repo> overview` | size, biggest communities, most-connected files |
| `structure <repo> find WORDS` | which nodes match, best name match first |
| `structure <repo> show REF` | one node: its community, what it points to, what points to it |
| `structure <repo> path A B` | the shortest chain from file A to file B |

![structure overview: node and edge counts, named communities, hub files](images/cli-structure-overview.png)

![structure path: the chain from llm_wiki.py to validate.py](images/cli-structure-path.png)

The most-connected files here are `scripts/repo.py` (40 links), `shared/utils.py` (25) and `shared/providers.py` (20). Change those with care.

Your AI assistant is told about these commands in `REPO_CONTEXT.md`, so it can use them too.

---

## 5. The module notes — `.2brain/modules/`

One note per meaningful directory, plus an `INDEX.md` with a module diagram. These are the notes mirrored into Obsidian. They are for **you**.

![The module index: a summary and a module map](images/module-index.png)

![One module note](images/module-note.png)

---

## 6. The architecture pages — `.2brain/arch/`

`overview.md` is a component diagram with a label on every arrow. Each component then has its own page with the real classes and methods behind it.

![The architecture overview diagram](images/arch-overview.png)

![One component page](images/arch-component.png)

Built by CodeBoarding. It is the slowest layer: about 70 s per file on a local 27B model.

---

## 7. The wiki — `.2brain/llm-wiki/`

`OVERVIEW.md` orients a first-time reader.

![The repository overview page](images/wiki-overview.png)

Next to it, every source file gets one page named `<path>.md`, with the sections **Purpose**, **Key elements**, **Relationships** and optional **Notes**. This is the page for `arch.py`:

![A generated per-file wiki page](images/wiki-page.png)

Those pages are written for machines: they are what `query` searches, so an assistant rarely has to open the source file.

Each page is checked before it is kept: required headings, symbols that really exist in the file, relationships that really exist in the graph. A bad page gets one correction round.

---

## 8. The files your AI reads

`REPO_CONTEXT.md` is what `CLAUDE.md` `@`-imports. It is a **router**, not a dump: "first contact → read this", "editing a file → read its page first", "how does X reach Y → run `structure`".

![REPO_CONTEXT.md: where to look, most-used code, cross-cutting flows](images/repo-context.png)

`EXECUTION.md` answers "how do I run, build and test this?" from the repo's own files (no LLM).

![EXECUTION.md: quick commands, scripts, workflows](images/execution.png)

---

## 9. Is it fresh?

![2brain check reporting a stale baseline and the changed files](images/cli-check.png)

```bash
2brain check <repo>            # compare HEAD with the recorded baseline
2brain hook <repo>             # warn after commits when it drifts
2brain <repo>                  # refresh: incremental, only what changed
```

What "changed" means for the wiki: the file's **hash**. Any edit rewrites that file's page; an untouched file costs no LLM call. A file with **no page yet** is always written, whatever git says. Committed or not does not matter.

---

## If something looks empty

| Symptom | Likely cause | Fix |
|---|---|---|
| map says many files use generated names | few or no wiki pages to take descriptions from | run `2brain wiki <repo>`, then `2brain map <repo>` |
| wiki warns about a small model | local model is under 14B | use a 14B+ preset (`--preset deep`) |
| map step failed after a good `all` | fetch needs network once, or the graph is missing | `2brain map <repo>`; the rest is kept |
| `all` ran no map | you passed `--no-map`, or you ran a single layer | run `2brain map <repo>` |

---

## Next

- Every command and flag: [2brain.md](2brain.md)
- How the layers work and when they refresh: [2brain-internals.md](2brain-internals.md)
- The map, its safety audit and tests: [graph-map.md](graph-map.md)
- Presets and providers: [presets.md](presets.md)
