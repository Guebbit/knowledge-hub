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
The `.2brain/map/` folder is gitignored.

The wrapper runs `map` in **two containers**:

| Step | Command in the container | Network | Mounts |
|---|---|---|---|
| 1. fetch | `repo.py map-fetch` (service `map-fetch`) | yes, the only step | per-user cache `${XDG_CACHE_HOME:-~/.cache}/2brain/floorplan` read-write (Windows: `%LOCALAPPDATA%\2brain\floorplan`) |
| 2. run | `repo.py map <repo>` (service `map-run`) | **none** (`network_mode: none`) | repo read-only except `.2brain/map` read-write; the cache **read-only** |

The pinned checkout lives in the cache, one folder per SHA, never inside the
repo and never inside the folder Floorplan may write. Both services are bare: no
vault, models, `.env`, credentials or API keys.

## Safety

Floorplan is third-party code that we execute. What is enforced, in code:

| Control | Where | Verified by |
|---|---|---|
| Pinned full 40-char SHA; after `git fetch <sha>` + checkout, `git rev-parse HEAD` must equal the pin or nothing runs and the checkout is deleted | `repo/floorplan.py` | unit tests (SHA shape, faked git); real fetch run |
| The fetch step repairs a cache that is not at the pin or not clean; the run step never fetches and refuses to run it | `fetch_floorplan`, `pinned_scripts` | real run, see Confinement tests (tamper) |
| **The run step has no network** | `network_mode: none` on `map-run` in both compose files | real run, see Confinement tests; text test on both compose files |
| **The checkout is read-only in the run step, and outside the folder Floorplan may write** | cache mounted `:ro`; `FLOORPLAN_CACHE_DIR` outside the repo | real run, see Confinement tests; unit tests |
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

Node's permission model does not restrict the network, so the network wall is
the container: the run step has `network_mode: none` (proved below). The audit
above is the second wall, and the pinned SHA is why it stays valid.

Re-checked in Phase 8: the imports of `scan.mjs` and `build.mjs` are exactly the
ones listed above (no `http`, `https`, `net`, `dgram`, `tls`, `dns`, `fetch`).
`child_process` appears in `lib/common.mjs` (read-only `git`), `refresh.mjs` and
`open.mjs`; the last two are not run. `fetch(` appears only in `open.mjs`.

### Why `--allow-child-process` is still granted

Floorplan runs read-only `git` (`ls-files`, `rev-parse`, ...) through
`child_process`, and Node's permission model has no way to allow one program
only. What limits it is the audit (it only ever spawns `git`), the read-only repo
mount, the empty environment, and the lack of network. A future version that
spawned something else would be caught by the pin, not by Node.

## Confinement tests

Run in Phase 8 with podman 6.1.3 / podman-compose 1.6.0, against vue-toolkit.
Each was run inside the `map-run` service, with the mounts the wrapper gives it.

| Test | Result |
|---|---|
| End to end: `scripts/2brain.sh map vue-toolkit` (fetch container, then run container) | 189 code files, 0 unassigned, run step 0.6 to 0.7 s, `index.html` written; vue-toolkit's `git status` unchanged |
| Network interfaces visible in the run container (`/proc/net/dev`) | only `lo` |
| `node -e "fetch('https://example.com')"` in the run container | `FAILED: EAI_AGAIN` (no DNS) |
| raw TCP `connect(('1.1.1.1', 443))` from Python (no DNS involved) | `Network is unreachable` |
| `touch` inside the checkout | `Read-only file system` |
| `touch /target-repo/x` (repo root) | `Read-only file system` |
| `touch /target-repo/.2brain/map/.t` | works (the one writable place) |
| Environment names visible in the run container | `HOME LANG PATH PWD TERM HOSTNAME GPG_KEY PYTHON_*` and the two telemetry-off flags: no API keys, tokens or `.env` values |
| Node's own wall, cache mounted **read-write** on purpose: `node --permission --allow-fs-write=<map dir>` writing into the checkout and into the cache root | both `ERR_ACCESS_DENIED`; the map dir write worked. So the mount and Node each block it on their own |
| Tamper: appended a line to the cached `scan.mjs` on the host, then ran the run step alone | `ERROR: no verified Floorplan 70be3f40 ... run `2brain map`, which fetches it first` |
| Tamper, then the full wrapper | fetch step re-fetched the pinned commit; the line was gone and the checkout's `git status` was clean; run step succeeded |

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

- Network confinement is now enforced by the container (see Confinement tests),
  but only on podman. Whether `network_mode: none` behaves the same under Docker
  Desktop is expected, not tried.
- The **fetch** step still has full network and runs our own code (`git fetch` of
  the pinned SHA, then `rev-parse`); it never runs Floorplan. Nothing blocks it
  from reaching hosts other than GitHub.
- Old checkouts are not cleaned up: bumping the pin leaves the previous SHA's
  folder in the cache. A leftover `.2brain/map/.floorplan-src/` from before
  Phase 8 is also left alone (it is gitignored and never used any more).
- A Windows or Docker (non-podman) run of the wrappers. `2brain.ps1` and
  `docker-compose.windows.yml` were edited the same way as the `.sh` and
  `docker-compose.yml`, but PowerShell is not installed here, so neither was
  executed; only the compose files' text is covered by tests. The Windows cache
  path (`%LOCALAPPDATA%\2brain\floorplan`) and Docker Desktop's handling of
  `:ro` file mounts are unconfirmed.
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
- `2brain map` pre-creates an empty `.2brain/map/` and the cache folder on the host
  (the wrapper needs them to mount them) even when the command then fails, e.g.
  on a missing graph.
- A cache folder owned by another user, or a Docker setup where the container's
  root is not the cache's owner: `git` may refuse the checkout ("dubious
  ownership"). The run step then fails closed with the "no verified Floorplan"
  error.
- Floorplan's later versions: the schema marker is `floorplan/architecture@1`.
