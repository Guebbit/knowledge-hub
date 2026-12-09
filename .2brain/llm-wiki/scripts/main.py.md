---
source: scripts/main.py
source_sha256: 4f511a8904c25aa5bd0d62e85b097a15ef2628c414fd5ea3435281d361885b50
context_sha256: 3ab491639941ef8f71f00199f69bbfd9890ef268ebec3a0f41490f50dd5a1c89
generated_at: 2026-12-09T00:05:54.588425+00:00
model: claude-code:claude-sonnet-5-5
---

# scripts/main.py

## Purpose
Entry point for the `2brain` CLI, which creates structured Obsidian notes via an LLM. It parses CLI arguments, resolves the LLM target (provider and model), and dispatches to one invocation mode. These modes include generating from a topic, digesting a file, exploring or splitting into subtopics, reworking, merging, and adding `[[wikilinks]]`. It writes the resulting note(s) into the vault. The heavy logic lives in the `brain` and `shared` modules.

## Key elements
- `INBOX` — default folder (`"Inbox"`) when neither `-f` nor a note's frontmatter names one.
- `_parse_frontmatter(path)` — returns the YAML frontmatter key/value pairs of a note as a dict.
- `_split_frontmatter(text)` — splits text into `(raw_frontmatter_block, body)`.
- `_title_from_filename(stem)` — turns a filename stem into a readable title.
- `_build_vault_index()` — `{path: title}` for every `.md` under `VAULT_PATH`, in a single `rglob` pass. The title comes from frontmatter, else from the filename.
- `_resolve_target(args)` — builds an `LlmTarget` from `--preset`, or from `config.PROVIDER` and `config.MODEL` if no preset is given. It calls `die()` for an undefined preset.
- `_write_note(...)` — writes `slugify(title).md` with `build_frontmatter(...)` prepended. If the file already exists, it appends today's ISO date to the filename.
- `_SubtopicContext` — frozen dataclass (`source`, `topic`, `use_context`) controlling what each subtopic note draws on.
- `_generate_subtopic(...)` — picks `generate_note`, `digest_subtopic` or `generate_note_with_context` depending on the context.
- `_explore_subtopics(...)` — calls `plan_notes`, then generates and writes one note per subtopic. It returns the last `LlmTarget` used.
- `_load_vault_titles(link)` — returns all vault titles when `--link` is set, otherwise `None`.
- `_build_parser()` — defines the CLI: `topic` (zero or more), `-f/--folder` (restricted to `FOLDERS`), `--title`, `--from-file`, `--prompt`, `--explore`, `--split N`, `--no-context`, `--rework`, `--preset`, `--link`, `--relink`, `--relink-all` and `--merge FILE...`.
- `_run_relink(args, target)` — adds wikilinks to one note, excluding its own title from the index, via `link_note`.
- `_run_relink_all(args, target)` — does the same for every vault note, or only one folder with `-f`.
- `_merge_folder(args, first)` — chooses the merge target folder: `-f`, else the first source's frontmatter `folder` if it is in `FOLDERS`, else `INBOX`.
- `_run_merge(...)` — merge-mode handler. Its body is not covered here.

Further mode handlers and `main()` are not covered here. The header docstring says `main()` validates the arguments and dispatches to exactly one mode handler.

## Relationships
- `scripts/brain/builder.py` — supplies `Generated`, `build_frontmatter`, `digest_note`, `digest_subtopic`, `generate_note`, `generate_note_with_context`, `link_note` and `plan_notes`. These do prompting and note construction.
- `scripts/brain/readers.py` — supplies `read_source` for reading input files.
- `scripts/shared/config.py` — supplies `FOLDERS`, `VAULT_PATH`, `PROVIDER`, `MODEL` and `PRESETS`.
- `scripts/shared/providers.py` — supplies `LlmTarget`, the provider/model pair passed to every builder call.
- `scripts/shared/utils.py` — supplies `UserError`, `die` and `slugify`.
- `scripts/shared/cli.py` — supplies `preflight_credentials`.
- `docker-compose.yml` — a graph neighbor, but the visible portion of the file shows no direct interaction.

## Notes
- Builder functions return a `Generated` object with `.body`, `.tags` and `.target`. Handlers carry `note.target` forward, so a provider fallback hit during a run stays local to that run.
- Subtopic notes use the planned subtopic as the title and ignore any LLM-suggested title.
- `-f` defaults to `None` rather than `Inbox`, so `--relink-all` can tell "no folder given" and scan the whole vault.
- `--split N` implies explore mode.
- The docstring lists supported providers as ollama, anthropic, openai, claude-code and copilot-cli, configured through presets in `.env`.
- The module docstring still names `config.py`, `providers.py`, `readers.py`, `builder.py` and `utils.py`, but the imports resolve to `shared.*` and `brain.*`.
