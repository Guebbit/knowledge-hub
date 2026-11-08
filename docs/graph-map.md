# Visual map from the graph (`2brain map`)

Status: implemented as an opt-in command. Everything below says what was run;
what was not run is in [Not verified](#not-verified).

Source: https://github.com/haydenschmitty/floorplan (MIT), pinned to commit
`70be3f40f9c2e061290b76027f180d9ff892edd6` (release 0.6.3).

## Decision

**Let Floorplan scan the repo itself, and give it only `architecture.json` +
`descriptions/*.json` built from our module tier.**

- `scan.mjs` does not take our graph. It reads the repo (`git ls-files`) and
  extracts imports and symbols with its own regexes. Re-creating its
  `scan.json` from graphify output would be the most code for the least gain.
- What Floorplan cannot compute is the meaning: which directories form a
  module and what each does. Our module tier and wiki pages hold that.
- No AI is needed. `scan.mjs` and `build.mjs` are plain Node. The Claude/Codex
  dependency is only the authoring step (replaced by our output) and the
  viewer's "Ask" bar, which shows "unavailable" (seen in screenshots). This
  respects the local-Ollama rule.
- Rejected: emitting Floorplan's final `graph.json` ourselves (its viewer
  expects the exact shape `build.mjs` makes, so we would re-implement it), and
  building nothing (the experiment worked).

## How to use

```
2brain graph <repo>      # once: the graph is required
2brain wiki  <repo>      # optional: gives the map its summaries
2brain map   <repo>      # writes <repo>/.2brain/map/index.html, prints its file:// URL
```

Opt-in: never part of `all`. No server is started; open the printed URL.
Floorplan's checkout is cached in `.2brain/map/.floorplan-src/`; the whole
`.2brain/map/` folder is gitignored.

## Safety

Floorplan is third-party code that we execute. What is enforced, in code:

| Control | Where | Verified by |
|---|---|---|
| Pinned full 40-char SHA; after `git fetch <sha>` + checkout, `git rev-parse HEAD` must equal the pin or nothing runs and the checkout is deleted | `repo/floorplan.py` | unit test with a faked git; real fetch run |
| A cached checkout is reused only if HEAD is the pin and `git status` is clean; otherwise re-fetched | same | real run: appended a line to `scan.mjs`, next run re-fetched and the line was gone |
| Nothing vendored; fetched at generate time | | `git status` of this repo is clean after runs |
| Node runs with `--permission`: read only the repo and the checkout, write only `.2brain/map/`, `--allow-child-process` (needed for `git`) | `repo/floorplan.py` | real check in the container: write outside the allowed dir → `ERR_ACCESS_DENIED`, read of `/etc/passwd` → `ERR_ACCESS_DENIED`, write inside the allowed dir → ok |
| Child env is an allow-list (`PATH HOME LANG LC_ALL TMPDIR`); API keys and tokens are not passed | same | unit test |
| The wrapper mounts the repo **read-only** and only `.2brain/map` read-write | `scripts/2brain.sh`, `2brain.ps1` | real run with the `.sh` wrapper through podman compose; repo `git status` clean afterwards |
| Floorplan's `--no-claude-md` always passed (it would otherwise write `CLAUDE.local.md` into the repo) | `repo/map_command.py` | read-only mount would also block it |

### Audit of what runs (commit `70be3f40`)

Read before pinning: `scripts/scan.mjs`, `scripts/build.mjs` and every file in
`scripts/lib/` (all of them are imported by one of the two).

- **Network:** none. The only Node built-ins imported are `node:fs`,
  `node:path`, `node:crypto`, `node:url` and `node:child_process`. No `http`,
  `https`, `net`, `fetch` or `WebSocket` use. (`http`/`https` appear only inside
  regexes that detect URLs in the scanned code.)
- **Process spawning:** one place, `lib/common.mjs` `execFileSync('git', ['-C', dir, ...])`.
  Git arguments used: `rev-parse`, `ls-files`, `config --get remote.origin.url`,
  `check-ignore`. All read-only. No `claude` or `codex` process is started by
  scan or build (those exist only in `serve.mjs`, which we never run).
- **`eval` / `new Function`:** none found.
- **Writes:** all go to the `--out` folder (`graph.json`, `index.html`,
  `query.mjs`, a copy of `serve.mjs`, `.gitignore`), except `lib/claudemd.mjs`
  (writes `CLAUDE.local.md` and `.git/info/exclude` in the repo), which only runs
  without `--no-claude-md`, and `lib/common.mjs` `mapDir()`, which can rename a
  legacy `show-code/` folder but is only reached when `--out` is not given.
- **Environment:** the only variables read are `CODEX_THREAD_ID`/`CODEX_SESSION_ID`
  (agent detection) and `FLOORPLAN_AGENT`.
- **Not run by us:** `serve.mjs` (the Ask-bar server, which spawns `claude -p`
  or `codex exec`), `describe.mjs`, `plan.mjs`, `open.mjs`, `recent.mjs`,
  `refresh.mjs`, `status.mjs`. The generated `index.html` and `query.mjs` were
  not audited line by line beyond the single `fetch('/')` noted below.

Node's permission model does not restrict the network. The audit above is why
that is acceptable; the fs confinement is defence in depth.

## Field mapping

Our module tier (`modules.select_modules`: directory → files) is the source for
nodes, not graphify communities: Floorplan assigns files to nodes by path glob,
deepest node wins, so directory-shaped modules map one to one.

| Floorplan field | Comes from | Notes |
|---|---|---|
| `project.name` | `repo_display_name(repo)` | the page's repo list still shows the container mount name `target-repo` |
| `nodes[].id` | module directory, `/` → `.` | illegal characters → `_`; made unique; `unassigned` is reserved |
| `nodes[].label` | last path segment | |
| `nodes[].parent` | nearest module that has a node | modules left out are skipped |
| `nodes[].paths` | `[<module dir>]` | no wildcard = also matches as a directory |
| root node | `paths: ["**"]`, label "Repository root" | only when the root module owns code; catches whatever no deeper node claims |
| `nodes[].kind` | `test` for a top-level tests tree, else `library` | the only kinds knowable without an LLM; no guessing `service`/`ui` |
| `nodes[].summary` | first sentence of the module note's `## Purpose`, markdown stripped, ≤ 200 chars | omitted when there is no note |
| `descriptions/2brain.json` `files[path].description` | first sentence of the wiki page's `## Purpose` | only files with a page; no blank entries; no `name` (Floorplan keeps its own generated name) |
| `edges[]` | graphify `calls` and `indirect_call` between two different mapped code files | `kind: call`, capped at 500 |
| not passed | `contains`, `defines`, `method` | structure |
| not passed | `imports`, `imports_from`, `re_exports` | Floorplan recomputes imports from source |
| not passed | `references`, `semantically_similar_to`, `conceptually_related_to`, `cites`, `shares_data_with`, `extends`, `implements`, `inherits` | fuzzy, or already an import |
| not used | graphify `community_name` | absent in the two graphs checked (js-toolkit); present in vue-toolkit but not mapped |

Floorplan's own scan decides which files are "code". The converter runs after
the scan and drops modules with no code file and edges to anything Floorplan
did not scan, because of the build behaviour recorded below.

## Measurements

All runs: `./scripts/2brain.sh map <scratch copy>` through podman compose,
repo mounted read-only, Node 22.23.2 and git 2.47.3 inside the project image,
network available (for the fetch).

| | vue-toolkit | this repo (knowledge-hub) |
|---|---|---|
| language | TypeScript | Python (61 `.py`) + shell |
| tracked files | 445 | 87 |
| Floorplan code files | 189 | 64 |
| module nodes | 22 | 3 (`patches`, `scripts`, `tests`) |
| extra call edges | 128 | 69 |
| files with a description | 171 | 0 (no wiki pages exist for this repo) |
| module summaries | yes (real notes) | none |
| wall time, first run (includes the fetch) | 2.5 s | 2.5 s |
| wall time, cached checkout | 0.6 s | not measured |
| wall time, re-fetch after tamper | 2.9 s | not measured |
| `index.html` | 2,357,102 bytes | 2,218,716 bytes |
| unassigned files | 0 (0.0%) | 0 (0.0%) |

Notes on how these were produced:

- vue-toolkit: its real graph, wiki pages and module notes, copied (without
  `node_modules`) to a scratch dir.
- this repo: no 2brain output existed for it, so the graph was produced with
  graphify's own AST extractor only (`graphify.extract.extract` on the tracked
  `.py`/`.ts`/`.js` files; no LLM pass), and there are no wiki pages or module
  notes. This shows scan, build and assignment on a Python repo. It does **not**
  show summaries on one.
- the vue-toolkit page was rendered headlessly from `file://` and screenshotted:
  module cards with our real summaries, import/call links, side panel, "Ask is
  unavailable" notice. The Python repo's page was built but not screenshotted.

### Resolved: a node whose directory has no code files

Tested by adding two such nodes by hand (`docs`, which holds only Markdown, and
a path that does not exist) to a generated `architecture.json` and running the
real `build.mjs`:

- **A warning, not an error.** `node "docsonly" path "docs" matches no included
  file`; the build still succeeded and wrote `index.html`.
- By contrast, an `edges[]` entry whose endpoint is a file Floorplan did not
  scan as code **is an error** and aborts the build (`... is a file that is not
  included (category docs)`). That is why the converter filters edges (and
  drops empty modules) using the scan's own file list.

## Licensing

- Floorplan: MIT; not copied into this repo. The checkout keeps its own
  `LICENSE`.
- `elk.bundled.js` (EPL-2.0) is inlined into every generated `index.html`, so
  a generated map contains EPL code. Fine for local use. If a map is ever
  published, keep `elkjs-LICENSE.md` from the checkout's `assets/vendor/` with it.

## Not verified

- Network confinement: node does not provide it. The fetch and the node steps
  run in the same container with network access. Only the audit (no network
  code in scan/build) stands between a future Floorplan version and the
  network, which is why the SHA is pinned; bumping it needs a new audit.
- A Windows or Docker (non-podman) run of the wrappers. `2brain.ps1` was edited
  the same way but never executed.
- The generated `index.html` and `query.mjs` were not audited beyond one
  `fetch('/', {cache: 'no-store'})`; the viewer is a 178 KB script that runs in
  your browser. Only a headless screenshot of the first screen was taken:
  click-through, search, Flows, Export, dark mode and the Start-here tour were
  not exercised.
- Anything bigger than vue-toolkit (445 files): scan time and `index.html` size
  at thousands of files, a multi-repo root, a monorepo.
- Other languages: only TypeScript (full pipeline) and Python (graph-only, no
  summaries) were run.
- Python repo with real wiki pages and module notes: not run (none exist for it).
- A fetch that fails (offline, GitHub down): the code raises a `UserError`
  naming the git failure and is unit-tested with a faked git, but it was not
  tried for real.
- GitHub serving a fetch by a full commit SHA is what worked here; whether it
  keeps doing so is up to GitHub.
- Behaviour when the repo path contains unusual characters or when `.2brain/map`
  already exists as something that is not a map.
- `2brain map` pre-creates an empty `.2brain/map/` on the host (the wrapper
  needs the directory to mount it) even when the command then fails, e.g. on a
  missing graph.
- Floorplan's later versions: the schema marker is `floorplan/architecture@1`.
