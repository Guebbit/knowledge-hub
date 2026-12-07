# Visual map from the graph (`2brain map`)

Status: implemented; it is the last step of `all` (`--no-map` skips it). Everything below says what was run;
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

A bare `2brain <repo>` / `2brain all <repo>` runs it for you as step 4/4; `2brain all <repo> --no-map` skips it. No server is started; open the printed URL.
The `.2brain/map/` folder is gitignored.

Inside `all`:

| Situation | What happens |
|---|---|
| graph, wiki or arch fails | `all` stops there; the map is not attempted |
| the map fails | a warning names the step, every other artifact is kept, the summary shows `Map  FAILED`, exit code 1 |
| `--no-map` | skipped; the summary shows `Map  skipped (--no-map)`. Any other command rejects the flag |

It runs in the same `scripts` container as every other layer. The wrapper also
mounts a per-user cache at `/floorplan`: `${XDG_CACHE_HOME:-~/.cache}/2brain/floorplan`
(Windows: `%LOCALAPPDATA%\2brain\floorplan`). The pinned checkout lives there, one
folder per SHA, never inside the repo. The map needs the network once, to fill that
cache; offline with an empty cache, the map step fails and `all` warns.

## Safety

Floorplan is third-party code that we execute. It follows CLAUDE.md "Third-party
software": the pin and the audit are the protection, with no sandbox of its own.

| Control | Where | Verified by |
|---|---|---|
| Pinned full 40-char SHA; after `git fetch <sha>` + checkout, `git rev-parse HEAD` must equal the pin or nothing runs and the checkout is deleted | `repo/floorplan.py` | unit tests (SHA shape, faked git); real fetch run |
| A cached checkout that is not at the pin or not clean is thrown away and fetched again before anything runs | `pinned_scripts` | unit tests; real tamper run (see Checks run) |
| No automatic update: a new version needs a pin bump and a fresh audit below | `FLOORPLAN_SHA` | — |
| Nothing vendored; fetched at run time into the per-user cache | | `git status` of this repo is clean after runs |
| Floorplan's `--no-claude-md` always passed (it would otherwise write `CLAUDE.local.md` into the repo) | `repo/map_command.py` | — |
| Each script is killed after 600 s | `run_script` | unit test |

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

The audit is the protection, and the pinned SHA is why it stays valid.

Re-checked in Phase 8: the imports of `scan.mjs` and `build.mjs` are exactly the
ones listed above (no `http`, `https`, `net`, `dgram`, `tls`, `dns`, `fetch`).
`child_process` appears in `lib/common.mjs` (read-only `git`), `refresh.mjs` and
`open.mjs`; the last two are not run. `fetch(` appears only in `open.mjs`.

## Checks run

Run after the map moved into the one `scripts` container (podman 6.1.3 / podman-compose 1.6.0).

| Check | Result |
|---|---|
| End to end: `scripts/2brain.sh map boilerplate-node-backend` (the repo whose map failed on the read-only mount before this change) | 2442 code files, 0 unassigned, 5.1 s; `index.html` written; `2BRAIN.html` refreshed and links the map |
| Tamper: appended a line to the cached `scan.mjs` on the host, then ran the wrapper | `Map : fetching Floorplan 70be3f40 (pinned)`; the line was gone, the checkout's `git status` was clean, HEAD equal to the pin; the map was built (8.5 s) |

## Repo name

Floorplan names a repository after its **folder**, and the container mounts every repo at
`/target-repo`, so its panels used to call every project `target-repo`.

- **Tried and rejected:** mounting the repo at `/work/<real-name>`. Under podman-compose 1.6.0
  the `:ro` mount came out mangled in 5 of 6 probes (`/work/<name>o`, no `ro`). A mount that
  changes shape between runs is not acceptable.
- **Used instead:** the mount stays `/target-repo`, like every other layer. Between Floorplan's
  two steps, `map_command.py` rewrites `rootName` and the matching `repos[].name` in the scan
  file (`graph_map.with_repo_name`, a pure function). The real name is the folder name on the
  host, which the wrapper passes in `REPO_HOST_PATH`.


## Field mapping

Our module tier (`modules.select_modules`: directory → files) is the source for
nodes, not graphify communities: Floorplan assigns files to nodes by path glob,
deepest node wins, so directory-shaped modules map one to one.

| Floorplan field | Comes from | Notes |
|---|---|---|
| `project.name` | `repo_display_name(repo)` | the page's repo list shows the real folder name: see *Repo name* below |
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
Node 22.23.2 and git 2.47.3 inside the project image, network available (for
the fetch). Measured in Phase 8, when the map ran in its own no-network
container; the Floorplan steps themselves are unchanged since. A larger repo
(boilerplate-node-backend, 2442 code files, 5.1 s) is in Checks run.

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

- Old checkouts are not cleaned up: bumping the pin leaves the previous SHA's
  folder in the cache. A leftover `.2brain/map/.floorplan-src/` from before
  Phase 8 is also left alone (it is gitignored and never used any more).
- A Windows or Docker (non-podman) run of the wrappers. `2brain.ps1` and
  `docker-compose.windows.yml` were edited the same way as the `.sh` and
  `docker-compose.yml`, but PowerShell is not installed here, so neither was
  executed; only `2brain.ps1`'s text is covered by tests. The Windows cache
  path (`%LOCALAPPDATA%\2brain\floorplan`) is unconfirmed.
- The generated `index.html` and `query.mjs` were not audited beyond one
  `fetch('/', {cache: 'no-store'})`; the viewer is a 178 KB script that runs in
  your browser. Only a headless screenshot of the first screen was taken:
  click-through, search, Flows, Export, dark mode and the Start-here tour were
  not exercised.
- A multi-repo root or a monorepo. (2442 code files was run; see Checks run.)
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
- A cache folder owned by another user, or a Docker setup where the container's
  root is not the cache's owner: `git` may refuse the checkout ("dubious
  ownership"). The check then fails, the re-fetch fails the same way, and the map
  stops with that git error instead of running unverified code.
- Floorplan's later versions: the schema marker is `floorplan/architecture@1`.
