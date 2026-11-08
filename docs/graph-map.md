# Visual map from the graph — decision (step 3.0)

Status: research only. No converter code exists yet (3.1 waits for a go).

Source studied: https://github.com/haydenschmitty/floorplan, commit `70be3f4`
(release 0.6.3, MIT). Read: `scan.mjs`, `build.mjs`, `viewer.html` (skimmed),
`references/schema.md`, `references/writing-descriptions.md`, the head of
`serve.mjs`.

## Decision

**Option (a), in a cheaper form than PLAN.md assumed: let Floorplan scan the
repo itself, and emit only `architecture.json` + `descriptions/*.json`.**

Reasons:

- `scan.mjs` does not take our graph. It reads the repo (`git ls-files`),
  extracts imports and symbols with its own regexes, and writes `scan.json`.
  Re-creating that format from graphify output would mean emulating its file
  records, resolved import edges, routes and externals. That is the most
  code for the least gain, and graphify's file-to-file edges are the same
  information Floorplan already recomputes.
- What Floorplan cannot compute is the *meaning*: which directories form a
  module, what each does. That is exactly what our module tier and wiki
  pages already hold. `architecture.json` (nodes) and `descriptions/*.json`
  (names and summaries) are where that goes.
- No AI is needed anywhere. `scan.mjs` and `build.mjs` are plain Node. The
  Claude/Codex dependency is only (1) the authoring step, which we replace
  with our own output, and (2) the viewer's "Ask" bar, which degrades to an
  "unavailable" notice (seen in the screenshot test below). This respects
  the local-Ollama rule.
- Option (b) (our own `graph.json` + only `viewer.html`) saves nothing: the
  viewer expects Floorplan's graph shape (`nodes`, `files`, `routes`, `links`,
  `flows`, `tour`, `health`, `screens`), so we would re-implement `build.mjs`.
- Option (c) is not warranted: the experiment worked end to end.

## Evidence (run on a scratch clone of vue-toolkit, 189 code files)

| step | result |
|---|---|
| `node scan.mjs . --out <dir>/.cache/scan.json` | 0.4 s, 189 code files, 22k loc |
| `node build.mjs . --out <dir> --no-claude-md` with a directory-derived `architecture.json` (17 nodes) | 0.1 s, 481 import links, 3 files unassigned (1.6%) |
| output | `index.html` 2.3 MB single file (ELK and fonts inlined) + `graph.json` 180 KB |
| opened from `file://` in headless Chromium | rendered: overview board, modules, import link between `tests` and `src`, side panel, Health, Start-here tour. No server needed |
| repo left clean | yes; `--out` keeps everything in the scratch dir and the map folder writes its own `.gitignore` |

The only network-looking thing in the page is `fetch('/', {cache:'no-store'})`
(auto-reload polling for `serve.mjs`); it is harmless from `file://`.

Node: the project image already has Node 22 and git 2.47 (`localhost/knowledge-hub_scripts`);
Floorplan needs Node 18+. The host has Node 24.

## What to feed it (field mapping)

Our module tier (`modules.select_modules`: directory → files) is the right
source for nodes, not graphify communities. Reason: Floorplan assigns files
to nodes by **path globs, deepest node wins** (`paths: ["src/internal"]` also
matches as a directory). Modules are directory-shaped, so they translate
one-to-one. Graphify communities are not directory-shaped; they could only be
expressed as one exact-file glob per file, which is large and fights the
viewer's folder grouping.

| Floorplan field | Comes from | Notes |
|---|---|---|
| `project.name` | `repo_display_name(repo)` | |
| `project.summary` | first paragraph of the module index note, if present | else omit |
| `nodes[].id` | module directory with `/` → `.` | must match `[A-Za-z0-9_.-]`; root module becomes e.g. `root` |
| `nodes[].label` | last path segment of the module directory | |
| `nodes[].parent` | nearest selected ancestor module | module tier already nests (`_parent`) |
| `nodes[].paths` | `[<module directory>]` | files directly in a split directory fall to the parent by the deepest-wins rule |
| `nodes[].kind` | `test` when the module is a test tree, otherwise `library` | the only kinds we can know without an LLM; do not guess `service`/`ui` |
| `nodes[].summary` | first sentence of the module note body | blank when no note; never invented |
| `descriptions/*.json` `files[path].name` | omit | Floorplan has a deterministic fallback name (`fallbackFileName`) |
| `descriptions/*.json` `files[path].description` | first sentence of the wiki page's `## Purpose` | only for files with a page; omit the key otherwise, do not write blanks |
| `edges[]` (extra) | graphify `links` between files in different modules whose `relation` is `calls`, `indirect_call`, `extends`, `implements`, `inherits` | `from`/`to` = file paths, `kind: "call"`, `label` = our relation |
| (not passed) | `contains`, `defines`, `method` | structure, not dependency |
| (not passed) | `imports`, `imports_from`, `re_exports` | Floorplan recomputes imports from source |
| (not passed) | `references`, `semantically_similar_to`, `conceptually_related_to`, `cites`, `shares_data_with` | fuzzy or semantic; would draw confident-looking arrows from guesses |
| `nodes[].tags` | graphify `community_name` when non-empty | optional; graphs without names (js-toolkit) get none |

Relations present in our real graphs (vue-toolkit): imports 814, contains 565,
imports_from 484, references 290, calls 195, extends 35, semantically_similar_to 21,
re_exports 17, implements 14, method 13, inherits 9, indirect_call 8.

## Cost of the converter (3.1), estimated

- `graph_map.py`, pure: modules + page texts + graph → two dicts (`architecture`,
  `descriptions`). Roughly 150 lines; the module and summary extraction reuse
  existing helpers (`select_modules`, `read_pages`, `split_frontmatter`).
- A runner that fetches Floorplan at a pinned commit into a cache dir,
  then calls `node scan.mjs` and `node build.mjs` with `--out .2brain/map`
  and `--no-claude-md`. All through the container, per CLAUDE.md.
- Opt-in only: `2brain map`.

## Licensing

- Floorplan: MIT. Its `LICENSE` must travel with any copied file.
- `elk.bundled.js`: EPL-2.0. `index.html` inlines it, so a generated map
  contains EPL code. Fine for local use. If a map is ever published, keep
  `vendor/elkjs-LICENSE.md`'s notice with it.
- Recommended: do **not** vendor anything into this repo. Fetch the pinned
  commit at generate time (`CHECKSUMS.txt` in Floorplan lists file digests we
  can verify against). The pin is one constant.

## Not verified

- `architecture.json` produced from a real module tier: the test used a
  crude top-two-directories split, not `select_modules` output and not real
  summaries. Mapping rules above are from reading the schema, not from a run.
- The `descriptions/*.json` path: read from `writing-descriptions.md`, but no
  description was fed in, so how the cards look with our one-sentence
  purposes is untested. The "189 files still use generated names" banner will
  show for any file we omit.
- Anything beyond vue-toolkit: no other language, no multi-repo root, no
  monorepo, no repo over a few hundred files. Scan time and `index.html`
  size at thousands of files are unknown.
- Running scan and build inside the container (Node 22 and git are present;
  the run itself was on the host with Node 24).
- A real browser session: only a headless screenshot of the first screen.
  Click-through, search, the Flows and Export features, and dark mode were
  not exercised.
- Fetching a pinned commit: not tried (the clone used `--depth 1` on the
  default branch). Whether `CHECKSUMS.txt` is complete and how to verify it
  is unchecked.
- Whether `build.mjs` accepts an `architecture.json` with a node for a
  directory containing no code files (it warns for unmatched globs; error vs
  warning at scale is unknown).
- Floorplan's later versions: schema is `floorplan/architecture@1`; any
  change upstream could break the converter, hence the pin.
