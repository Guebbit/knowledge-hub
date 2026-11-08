#!/usr/bin/env python3
"""
2brain — create a structured Obsidian note via AI.

Entry point. Parses CLI arguments, applies the active preset, then calls the
right builder function and writes the note(s) to the vault.

The heavy logic lives in:
  config.py    — env vars and constants
  providers.py — LLM adapters (Ollama, Anthropic, OpenAI)
  readers.py   — file readers (text, PDF, audio, HTML)
  builder.py   — prompts and note construction
  utils.py     — die(), slugify()

Usage:
  python main.py "topic" [-f Folder] [--title "Title"]
  python main.py --from-file path/to/file.md [-f Guides] [--title "Title"]
  python main.py --from-file notes.md --prompt "focus on setup steps, skip theory"
  python main.py "topic" --explore -f Guides
  python main.py --from-file notes.md --split 4 -f Guides
  python main.py --rework vault/Guides/my-note.md
  python main.py "topic" --preset deep
  python main.py "topic" --preset fast --explore
  python main.py "topic" --link                    # generate + add [[wikilinks]] to vault notes
  python main.py --relink vault/Reference/Ollama.md  # add [[wikilinks]] to one existing note
  python main.py --relink-all                      # add [[wikilinks]] to all notes in the vault
  python main.py --relink-all -f Reference         # limit to one folder

Supported file types: .md .txt .pdf .html .mp3 .mp4 .wav .m4a .webm .ogg .flac
Supported providers:  ollama | anthropic | openai | claude-code | copilot-cli  (set via presets in .env)
"""
import argparse
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from brain.builder import (
    Generated,
    build_frontmatter,
    digest_note,
    digest_subtopic,
    generate_note,
    generate_note_with_context,
    link_note,
    plan_notes,
)
from brain.readers import read_source
from shared import config
from shared.cli import preflight_credentials
from shared.config import FOLDERS, VAULT_PATH
from shared.providers import LlmTarget
from shared.utils import UserError, die, slugify

# --- Helpers -----------------------------------------------------------------

# Folder used when neither -f nor a note's own frontmatter names one.
INBOX = "Inbox"


def _parse_frontmatter(path: Path) -> dict[str, str]:
    """Return all key-value pairs from a note's YAML frontmatter as a dict."""
    result: dict[str, str] = {}
    in_frontmatter = False
    for line in path.read_text().splitlines():
        if line.strip() == "---":
            if not in_frontmatter:
                in_frontmatter = True
                continue
            break  # second --- means frontmatter ended
        if in_frontmatter and ":" in line:
            key, _, value = line.partition(":")
            result[key.strip()] = value.strip().strip("\"'")
    return result


def _title_from_filename(stem: str) -> str:
    """Turn a filename stem into a readable title: "my-notes" → "my notes"."""
    return stem.replace("-", " ").replace("_", " ")


def _build_vault_index() -> dict:
    """Return {path: title} for every .md in the vault. Single rglob pass shared by all callers."""
    index = {}
    for md_file in sorted(VAULT_PATH.rglob("*.md")):
        fm = _parse_frontmatter(md_file)
        index[md_file] = fm.get("title") or _title_from_filename(md_file.stem)
    return index


def _split_frontmatter(text: str) -> tuple[str, str]:
    """Return (raw_frontmatter_block, body). Frontmatter block includes both --- delimiters."""
    lines = text.splitlines(keepends=True)
    if not lines or lines[0].strip() != "---":
        return "", text
    for i, line in enumerate(lines[1:], 1):
        if line.strip() == "---":
            return "".join(lines[: i + 1]), "".join(lines[i + 1:])
    return "", text


def _resolve_target(args: argparse.Namespace) -> LlmTarget:
    """The target for this run: --preset if given, else the DEFAULT_PRESET provider and model."""
    if not args.preset:
        return LlmTarget(config.PROVIDER, config.MODEL)
    name = args.preset.lower()
    if name not in config.PRESETS:
        die(f"preset '{name}' not defined — add PRESET_{name.upper()}=provider:model to .env")
    # tuple unpacking: PRESETS["deep"] = ("openai", "gpt-4o")
    return LlmTarget(*config.PRESETS[name])


def _write_note(content: str, tags: list[str], title: str, folder: str, folder_path: Path) -> None:
    """Write a single note to disk. Appends today's date to filename if it already exists."""
    filename = slugify(title) + ".md"
    filepath = folder_path / filename
    if filepath.exists():
        # avoid silently overwriting a note with the same slug
        filepath = folder_path / (slugify(title) + f"-{date.today().isoformat()}.md")
    filepath.write_text(build_frontmatter(title, tags, folder) + content)
    print(f"Created  : {filepath}")


@dataclass(frozen=True)
class _SubtopicContext:
    """What each subtopic note may draw on, beyond its own title.

    - `use_context` False  → each subtopic is written from scratch.
    - `source` given       → each subtopic is extracted from that source text.
    - otherwise            → each subtopic is written as part of the parent `topic`.
    """

    source: str | None
    topic: str | None
    use_context: bool


def _generate_subtopic(
    subtopic: str, context: _SubtopicContext, args: argparse.Namespace, vault_titles: list[str] | None, target: LlmTarget
) -> Generated:
    """Generate one subtopic note with whichever generator the context calls for."""
    if not context.use_context:
        return generate_note(subtopic, target, vault_titles=vault_titles)
    if context.source is not None:
        return digest_subtopic(subtopic, context.source, target, prompt=args.prompt, vault_titles=vault_titles)
    return generate_note_with_context(subtopic, context.topic, target, vault_titles=vault_titles)


def _explore_subtopics(
    plan_content: str,
    context: _SubtopicContext,
    args: argparse.Namespace,
    folder: str,
    vault_titles: list[str] | None,
    target: LlmTarget,
) -> LlmTarget:
    """Plan subtopics from `plan_content`, then generate and write one note each; return the last target used."""
    subtopics, target = plan_notes(plan_content, target, n=args.split)
    print(f"Subtopics: {', '.join(subtopics)}")
    for subtopic in subtopics:
        print(f"Generating: '{subtopic}' ...")
        note = _generate_subtopic(subtopic, context, args, vault_titles, target)
        target = note.target
        # llm_title is ignored — plan titles are already short
        _write_note(note.body, note.tags, subtopic, folder, VAULT_PATH / folder)
    return target


def _load_vault_titles(link: bool) -> list[str] | None:
    """Load every vault note title when --link is set, else None (no wikilink context)."""
    if not link:
        return None
    vault_titles = list(_build_vault_index().values())
    print(f"Linking  : vault index loaded ({len(vault_titles)} notes)")
    return vault_titles


# --- CLI ---------------------------------------------------------------------

def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Create a structured Obsidian note via AI")

    # nargs="*" — zero or more positional args; multiple = chain mode (one note per topic)
    parser.add_argument("topic", nargs="*", help="What to write a note about; pass multiple to create one note per topic")

    # choices= restricts accepted values — argparse rejects anything not in the list
    # default=None so --relink-all can detect "no -f given" and scan the whole vault
    parser.add_argument("-f", "--folder", choices=FOLDERS, default=None,
                        help="Target vault folder (default: Inbox)")
    parser.add_argument("--title", help="Override the auto-generated note title")
    parser.add_argument("--from-file", metavar="FILE",
                        help="Digest an existing file instead of generating from scratch")
    parser.add_argument("--prompt", metavar="INSTRUCTIONS",
                        help="Extra instructions when digesting a file (e.g. 'focus on X, skip Y')")
    # action="store_true" — flag with no value; True if passed, False otherwise
    parser.add_argument("--explore", action="store_true",
                        help="Split into multiple notes; AI decides how many (usually 3-6)")
    parser.add_argument("--split", type=int, metavar="N",
                        help="Split into exactly N notes (implies explore mode)")
    # dest= renames the attribute — argparse turns --no-context into args.no_context (valid Python)
    parser.add_argument("--no-context", action="store_true", dest="no_context",
                        help="Generate each subtopic independently without source context")
    parser.add_argument("--rework", metavar="FILE",
                        help="Rework an existing vault note in place (overwrites the file)")
    parser.add_argument("--preset", metavar="NAME",
                        help="Use a named preset (overrides DEFAULT_PRESET from .env)")
    parser.add_argument("--link", action="store_true",
                        help="Scan the vault and pass all note titles to the AI so it can add [[wikilinks]] while generating")
    parser.add_argument("--relink", metavar="FILE",
                        help="Add [[wikilinks]] to a single existing note without regenerating its content")
    parser.add_argument("--relink-all", action="store_true", dest="relink_all",
                        help="Add [[wikilinks]] to all notes in the vault (use -f to limit to one folder)")
    parser.add_argument("--merge", nargs="+", metavar="FILE",
                        help="Merge two or more files into one note (combine with --explore to split the result)")
    return parser


# --- Mode handlers -----------------------------------------------------------
# One function per invocation mode. main() validates + dispatches to exactly one.
# Each takes the LlmTarget to start on; any fallback it hits stays local to the run.

def _run_relink(args: argparse.Namespace, target: LlmTarget) -> None:
    """Add [[wikilinks]] to a single existing note without regenerating it."""
    src = Path(args.relink)
    if not src.exists():
        die(f"file not found: {src}")
    fm = _parse_frontmatter(src)
    current_title = fm.get("title") or src.stem
    vault_titles = [t for t in _build_vault_index().values() if t != current_title]
    fm_raw, body = _split_frontmatter(src.read_text())
    print(f"Relinking: {src} ({len(vault_titles)} notes in index) ...")
    new_body, _ = link_note(body, vault_titles, target)
    src.write_text(fm_raw + "\n" + new_body.strip() + "\n")
    print(f"Done     : {src}")


def _run_relink_all(args: argparse.Namespace, target: LlmTarget) -> None:
    """Add [[wikilinks]] to every note in the vault (or one folder with -f)."""
    vault_index = _build_vault_index()
    all_titles = list(vault_index.values())
    if args.folder:
        folder_path = VAULT_PATH / args.folder
        items = [(p, t) for p, t in vault_index.items() if p.parent == folder_path]
    else:
        items = list(vault_index.items())
    print(f"Relinking: {len(items)} notes ({len(all_titles)} in index) ...")
    for note, current_title in items:
        titles_without_self = [t for t in all_titles if t != current_title]
        fm_raw, body = _split_frontmatter(note.read_text())
        print(f"  → {note.name} ...")
        new_body, target = link_note(body, titles_without_self, target)
        note.write_text(fm_raw + "\n" + new_body.strip() + "\n")
    print(f"Done     : {len(items)} notes relinked")


def _merge_folder(args: argparse.Namespace, first: Path) -> str:
    """Target folder for a merge: -f, else the first source's own frontmatter folder, else Inbox."""
    if args.folder:
        return args.folder
    folder = _parse_frontmatter(first).get("folder")
    return folder if folder in FOLDERS else INBOX


def _run_merge(args: argparse.Namespace, target: LlmTarget) -> None:
    """Merge two or more files into one note (or split the result with --explore)."""
    paths = [Path(p) for p in args.merge]
    for p in paths:
        if not p.exists():
            die(f"file not found: {p}")

    combined = "\n\n".join(
        f"--- SOURCE: {p.name} ---\n\n{read_source(p)}" for p in paths
    )

    title = args.title or _title_from_filename(paths[0].stem)
    folder = _merge_folder(args, paths[0])
    folder_path = VAULT_PATH / folder
    folder_path.mkdir(parents=True, exist_ok=True)

    vault_titles = _load_vault_titles(args.link)

    print(f"Merging  : {len(paths)} file(s) → '{title}' ...")

    if args.explore or args.split is not None:
        context = _SubtopicContext(source=combined, topic=None, use_context=True)
        _explore_subtopics(combined, context, args, folder, vault_titles, target)
    else:
        note = digest_note(combined, target, prompt=args.prompt, vault_titles=vault_titles)
        _write_note(note.body, note.tags, args.title or note.title or title, folder, folder_path)


def _run_rework(args: argparse.Namespace, target: LlmTarget) -> None:
    """Rework an existing vault note in place (overwrites the file)."""
    src = Path(args.rework)
    if not src.exists():
        die(f"file not found: {src}")
    fm = _parse_frontmatter(src)
    folder = fm.get("folder") if fm.get("folder") in FOLDERS else (args.folder or INBOX)
    title = args.title or fm.get("title") or _title_from_filename(src.stem)
    print(f"Reworking: {src}")
    note = digest_note(read_source(src), target, prompt=args.prompt)
    src.write_text(build_frontmatter(args.title or note.title or title, note.tags, folder) + note.body)
    print(f"Done     : {src}")


def _run_chain(args: argparse.Namespace, target: LlmTarget) -> None:
    """Chain mode: one note (or one explore/split batch) per positional topic."""
    folder = args.folder or INBOX
    folder_path = VAULT_PATH / folder
    folder_path.mkdir(parents=True, exist_ok=True)
    vault_titles = _load_vault_titles(args.link)
    print(f"Target   : {folder_path}")
    print(f"Chain    : {len(args.topic)} topics")
    for i, t in enumerate(args.topic, 1):
        print(f"\n[{i}/{len(args.topic)}] '{t}' ...")
        if args.explore or args.split is not None:
            context = _SubtopicContext(source=None, topic=t, use_context=not args.no_context)
            target = _explore_subtopics(t, context, args, folder, vault_titles, target)
        else:
            note = generate_note(t, target, vault_titles=vault_titles)
            target = note.target
            _write_note(note.body, note.tags, note.title or t, folder, folder_path)


def _single_source(args: argparse.Namespace) -> tuple[str | None, Path | None, str | None]:
    """(topic, source file, title) for single-topic mode; dies when --from-file is missing."""
    topic = args.topic[0] if args.topic else None
    if not args.from_file:
        return topic, None, args.title or topic
    src = Path(args.from_file)
    if not src.exists():
        die(f"file not found: {src}")
    # .stem = filename without extension → "my-notes.md" becomes "my notes"
    return topic, src, args.title or _title_from_filename(src.stem)


def _run_single(args: argparse.Namespace, target: LlmTarget) -> None:
    """Single-topic mode: generate or digest one topic, optionally explore/split."""
    topic, src, title = _single_source(args)

    folder = args.folder or INBOX
    folder_path = VAULT_PATH / folder
    folder_path.mkdir(parents=True, exist_ok=True)  # create folder if it doesn't exist yet
    print(f"Target   : {folder_path}")

    vault_titles = _load_vault_titles(args.link)

    # "args.split is not None" not "args.split" — because --split 0 would be falsy but valid
    if args.explore or args.split is not None:
        plan_content = read_source(src) if src else topic
        print(f"Planning : subtopics for '{title}' ...")
        context = _SubtopicContext(
            source=plan_content if src else None, topic=topic, use_context=not args.no_context
        )
        _explore_subtopics(plan_content, context, args, folder, vault_titles, target)
        return

    if src:
        print(f"Digesting: {src.name} ...")
        note = digest_note(read_source(src), target, prompt=args.prompt, vault_titles=vault_titles)
    else:
        print(f"Generating: '{title}' ...")
        note = generate_note(topic, target, vault_titles=vault_titles)
    # Priority: explicit --title > LLM suggestion > original topic/filename
    _write_note(note.body, note.tags, args.title or note.title or title, folder, folder_path)


def _dispatch(args: argparse.Namespace, target: LlmTarget) -> None:
    """Run exactly one mode handler (order matters — first match wins)."""
    if args.relink:
        _run_relink(args, target)
    elif args.relink_all:
        _run_relink_all(args, target)
    elif args.merge:
        _run_merge(args, target)
    elif args.rework:
        _run_rework(args, target)
    elif args.topic and len(args.topic) > 1:
        _run_chain(args, target)
    else:
        _run_single(args, target)


def main() -> None:
    parser = _build_parser()
    args = parser.parse_args()

    if not args.rework and not args.relink and not args.relink_all and not args.from_file and not args.topic and not args.merge:
        parser.error("provide a topic (or multiple topics to chain), --from-file, --rework, --relink, --relink-all, or --merge")

    target = preflight_credentials(_resolve_target(args))
    print(f"Provider : {target.provider}  |  Model: {target.model}")

    # The handlers raise UserError (a failed LLM call, a missing CLI); this is the one place that turns it into an exit.
    try:
        _dispatch(args, target)
    except UserError as exc:
        die(str(exc))


# Only runs when executed directly (python main.py ...), not when imported
if __name__ == "__main__":
    main()
