# 2brain after use — a quick look

One command:

```bash
2brain ~/Work/my-repo
```

It builds a `.2brain/` folder and a visual map. Below is what a **person** gets out of it. Every image is from a real run on this repo (knowledge-hub).

**Start here:** double-click `2BRAIN.html` in the repo root. It is one page of links to everything below. Every `2brain` run rewrites it, and also writes browser copies of the notes in `.2brain/view/`, so Mermaid diagrams draw instead of showing as text. Both are gitignored.

> In a hurry? This page is the short version. The [10-minute tour](tour.md) goes through every file.

| Step | Builds |
|---|---|
| `graph` | the code graph, run facts, search index |
| `wiki` | one page per file + module notes |
| `arch` | architecture diagrams |
| `map` | the visual map (about 1 second) |

Measured on this repo with a 27B model partly on CPU: the **first run took 1h20m**. A later run after small edits took **9m33s**. Skip the map with `--no-map`.

---

## 1. The map — see the app as boxes

Open `.2brain/map/index.html` in a browser. No server needed.

![The map overview: three modules and the imports between them](images/map-overview.png)

Double-click a box to go inside. Every card carries a one-line description written from the wiki.

![Inside the scripts module: sub-folders, files, and who uses what](images/map-inside-module.png)

A quick Health check and a search bar come with it.

![Health check panel](images/map-health.png)

---

## 2. The wiki page — what one file does, in plain words

Every source file gets a page: Purpose, Key elements, Relationships. Here is the one for `arch.py`.

![A generated wiki page](images/wiki-page.png)

---

## 3. Module notes — the app, one folder at a time

One note per folder, with a diagram. These are the notes mirrored into Obsidian.

![The module index with a module diagram](images/module-index.png)

---

## 4. Architecture — how the parts talk

A diagram with a label on every arrow, then one page per component.

![The architecture overview diagram](images/arch-overview.png)

---

## 5. The graph explorer — every function as a dot

`.2brain/graphify-out/graph.html`. Colours are communities of code that belong together.

![The interactive code graph](images/graph-communities.png)

---

## 6. Ask from the terminal

| You type | You get |
|---|---|
| `2brain query . "how does the wiki decide a page is stale"` | ranked files to open |
| `2brain structure . path A B` | the chain of files from A to B |
| `2brain check .` | is it out of date? |

![2brain query](images/cli-query.png)

![2brain structure path](images/cli-structure-path.png)

---

## What your AI assistant gets

Not for looking at, so no screenshot:

- `.2brain/REPO_CONTEXT.md`: the file `CLAUDE.md` imports. It tells the assistant where to look first.
- The wiki pages above, so it rarely has to open the source.
- `.2brain/EXECUTION.md`: how to run, build and test the repo.

---

## Keeping it fresh

Run `2brain <repo>` again. It only redoes what changed:

- a **new file** gets a page;
- a file you **edited**, even by one line, gets its page rewritten;
- a file you did **not touch** is skipped, with no model call.

Next: the [10-minute tour](tour.md), every command in [2brain.md](2brain.md), the map's safety audit in [graph-map.md](graph-map.md).
