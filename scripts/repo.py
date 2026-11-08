#!/usr/bin/env python3
"""
2brain — repository intelligence pipeline for any codebase.

Usage (via 2brain.sh alias) — one subcommand per category:
  2brain .                                # every layer: graph + wiki + arch (same as: 2brain all .)
  2brain all . --force-all                # every layer, rebuilt from scratch
  2brain graph .                          # graph layer only (extract + execution + index + AI injection)
  2brain graph . --update                 # incremental graphify update + orchestration
  2brain check .                          # staleness check vs last baseline
  2brain hook .                           # install stale-warning post-commit hook
  2brain query . "how do I run tests?" --top-k 5
  2brain structure . path src/a.ts src/b.ts   # how does a reach b? (JSON; also: overview, find WORDS, show REF)
  2brain remember . "Use pytest -q for unit tests" --kind runbook
  2brain reindex .                        # rebuild semantic index + selected AI injection from existing artifacts
  2brain wiki .                           # incremental LLM wiki (changed files + 2-hop graph neighbors)
  2brain wiki . src/auth.ts src/db.ts     # target specific files (+ their graph neighbors)
  2brain wiki . --force-all               # full wiki rebuild (ignore cache and baseline)
  2brain wiki . --dry-run                 # list pages that would be regenerated (no LLM calls)
  2brain wiki . --no-mirror-vault         # skip the vault mirror (on by default when a vault exists)
  2brain . --exclude '**/*.test.ts'       # set the documented scope (persists to <repo>/.2brainignore)
  2brain . --include 'src/**,api/**'      # document only these paths
  2brain . --rescope                      # re-ask the include/exclude prompt
  2brain map .                            # opt-in visual map: .2brain/map/index.html (Floorplan, pinned; never part of `all`)
  2brain arch .                           # architecture layer: component pages + Mermaid diagrams (CodeBoarding)
  2brain arch . --force-all               # full re-analysis (ignore CodeBoarding incremental baseline)
  2brain arch . --dry-run                 # report full-vs-incremental without calling the LLM

A bare `2brain <repo>` runs all three layers in order. Its graph step is
incremental whenever graphify output already exists, so re-running is cheap;
--force-all rebuilds every layer from scratch.

The wiki step also builds the module tier (repo/modules.py): one note per
meaningful directory, written from the per-file pages. That tier and the arch
pages are mirrored into vault/Projects/<repo-name>/Generated/ whenever a vault is
found at VAULT_PATH; per-file llm-wiki pages are machine-tier and stay in the repo.
Set REPO_MIRROR_VAULT=0 in .env, or pass --no-mirror-vault, to turn mirroring off.

Which files get documented is a per-repo scope kept in <repo>/.2brainignore —
2brain asks once, on the first run, and the file is hand-editable afterwards.
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Callable
from pathlib import Path

from repo import scope as repo_scope
from repo.commands import LayerTargets, run_all, run_arch, run_wiki
from repo.hook import install_hook
from repo.injection import AI_TARGETS
from repo.layers import STRUCTURE_ACTIONS, run_graph, run_query, run_reindex, run_remember, run_structure
from repo.map_command import run_map, run_map_fetch
from repo.options import RunOptions, resolve_ai_target, resolve_mirror_vault
from repo.presets import ARCH_PRESET_KEYS, GRAPH_PRESET_KEYS, WIKI_PRESET_KEYS, resolve_preset
from repo.state import check
from repo.summary import print_summary
from repo.vault import repo_display_name
from shared import config
from shared.cli import preflight_credentials
from shared.providers import LlmTarget
from shared.utils import UserError, die

# Subcommand handlers take the parsed args and return the process exit code.
Handler = Callable[[argparse.Namespace], int]

# Help text shared by every command that accepts --ai-target.
_AI_TARGET_HELP = "Generate integration files only for one target: claude, copilot, cursor, or neutral"

# Help text shared by the commands that accept the scope flags.
_INCLUDE_HELP = (
    "Only document these paths (comma-separated gitignore-style patterns, "
    "e.g. 'src/**,api/**'); persists to .2brainignore"
)
_EXCLUDE_HELP = (
    "Never document these paths (comma-separated gitignore-style patterns, "
    "e.g. '**/*.test.ts,docs/**'); persists to .2brainignore"
)
_RESCOPE_HELP = "Re-ask the include/exclude prompt even when .2brainignore already exists"


def _target_for(preset: str | None, env_keys: tuple[str, ...] = GRAPH_PRESET_KEYS) -> LlmTarget:
    """Resolve a layer's target from --preset or env, and settle its credentials before the run."""
    return preflight_credentials(resolve_preset(preset, env_keys))


def _announce_target(target: LlmTarget) -> None:
    """Print the provider and model the run will use."""
    print(f"Provider : {target.provider}  |  Model: {target.model}")


def _announce_run(options: RunOptions) -> None:
    """Print the AI target and vault line for a real (non-dry) run."""
    print(f"AI target: {options.ai_target}")
    print(f"Vault    : {config.VAULT_PATH if options.mirror_vault else 'mirroring off'}")


def _run_options(args: argparse.Namespace) -> RunOptions:
    """Resolve the shared run options from the flags; a dry run skips the AI-target prompt."""
    mirror_vault, mirror_explicit = resolve_mirror_vault(args.mirror_vault)
    return RunOptions(
        ai_target="neutral" if args.dry_run else resolve_ai_target(args.ai_target),
        force_all=args.force_all,
        dry_run=args.dry_run,
        mirror_vault=mirror_vault,
        mirror_explicit=mirror_explicit,
    )


def _cmd_all(args: argparse.Namespace) -> int:
    """`2brain all`: graph, wiki and arch in order, each on its own preset."""
    mirror_vault, mirror_explicit = resolve_mirror_vault(args.mirror_vault)
    options = RunOptions(
        ai_target=resolve_ai_target(args.ai_target),
        force_all=args.force_all,
        dry_run=False,
        mirror_vault=mirror_vault,
        mirror_explicit=mirror_explicit,
    )
    scope = repo_scope.resolve(args.repo, cli_include=args.include, cli_exclude=args.exclude, rescope=args.rescope)
    print(f"AI target: {options.ai_target}")
    print(f"Scope    : {scope.describe()}")
    print(f"Vault    : {config.VAULT_PATH if mirror_vault else 'mirroring off'}")

    settled: dict[LlmTarget, LlmTarget] = {}

    def settle(target: LlmTarget) -> LlmTarget:
        """Preflight each distinct target once, so a shared missing key asks once."""
        if target not in settled:
            settled[target] = preflight_credentials(target)
        return settled[target]

    targets = LayerTargets(
        graph=settle(resolve_preset(args.preset, GRAPH_PRESET_KEYS)),
        wiki=settle(resolve_preset(args.preset, WIKI_PRESET_KEYS)),
        arch=settle(resolve_preset(args.preset, ARCH_PRESET_KEYS)),
    )
    run_all(args.repo, targets, options, scope=scope)
    return 0


def _cmd_graph(args: argparse.Namespace) -> int:
    """`2brain graph`: graphify + execution + memory + index + AI injection."""
    target = _target_for(args.preset)
    ai_target = resolve_ai_target(args.ai_target)
    _announce_target(target)
    print(f"AI target: {ai_target}")
    run_graph(args.repo, target, ai_target=ai_target, update=args.update)
    return 0


def _cmd_check(args: argparse.Namespace) -> int:
    """`2brain check`: staleness verdict as the exit code."""
    return check(args.repo)


def _cmd_hook(args: argparse.Namespace) -> int:
    """`2brain hook`: install the post-commit staleness hook."""
    return install_hook(args.repo)


def _cmd_reindex(args: argparse.Namespace) -> int:
    """`2brain reindex`: rebuild index, context and injection from existing artifacts."""
    target = _target_for(args.preset)
    ai_target = resolve_ai_target(args.ai_target)
    _announce_target(target)
    print(f"AI target: {ai_target}")
    run_reindex(args.repo, target, ai_target=ai_target)
    return 0


def _cmd_query(args: argparse.Namespace) -> int:
    """`2brain query`: semantic retrieval over the repo artifacts."""
    run_query(args.repo, args.text, max(1, args.top_k))
    return 0


def _cmd_structure(args: argparse.Namespace) -> int:
    """`2brain structure`: overview / find / show / path over the graphify graph."""
    return run_structure(args.repo, args.action, args.words, kind=args.kind, limit=max(1, args.limit), pretty=args.pretty)


def _cmd_map(args: argparse.Namespace) -> int:
    """`2brain map`: build the opt-in visual map with Floorplan."""
    return run_map(args.repo)


def _cmd_map_fetch(_args: argparse.Namespace) -> int:
    """`map-fetch`: the wrapper's network step; fetch and verify the pinned Floorplan."""
    return run_map_fetch()


def _cmd_remember(args: argparse.Namespace) -> int:
    """`2brain remember`: persist a memory entry and rebuild the layers."""
    target = _target_for(args.preset)
    ai_target = resolve_ai_target(args.ai_target)
    _announce_target(target)
    print(f"AI target: {ai_target}")
    run_remember(args.repo, target, ai_target=ai_target, text=args.text, kind=args.kind, source=args.source)
    return 0


def _cmd_wiki(args: argparse.Namespace) -> int:
    """`2brain wiki`: per-file pages plus the module tier, incrementally."""
    if args.files and args.force_all:
        die("cannot combine explicit FILE targets with --force-all")
    target = _target_for(args.preset, WIKI_PRESET_KEYS)
    options = _run_options(args)
    scope = repo_scope.resolve(
        args.repo,
        cli_include=args.include,
        cli_exclude=args.exclude,
        rescope=args.rescope,
        interactive=not args.dry_run,
    )
    _announce_target(target)
    print(f"Scope    : {scope.describe()}")
    if not options.dry_run:
        _announce_run(options)
    run_wiki(args.repo, target, options, scope=scope, target_files=args.files)
    print_summary(f"2brain wiki · {repo_display_name(args.repo)}")
    return 0


def _cmd_arch(args: argparse.Namespace) -> int:
    """`2brain arch`: architecture pages and diagrams via CodeBoarding."""
    target = _target_for(args.preset, ARCH_PRESET_KEYS)
    options = _run_options(args)
    _announce_target(target)
    if not options.dry_run:
        _announce_run(options)
    run_arch(args.repo, target, options)
    print_summary(f"2brain arch · {repo_display_name(args.repo)}")
    return 0


# Subcommand name → handler. The parser (below) must define exactly these.
_HANDLERS: dict[str, Handler] = {
    "all": _cmd_all,
    "graph": _cmd_graph,
    "check": _cmd_check,
    "hook": _cmd_hook,
    "reindex": _cmd_reindex,
    "query": _cmd_query,
    "structure": _cmd_structure,
    "map": _cmd_map,
    "map-fetch": _cmd_map_fetch,
    "remember": _cmd_remember,
    "wiki": _cmd_wiki,
    "arch": _cmd_arch,
}


def _with_default_command(argv: list[str], commands: tuple[str, ...]) -> list[str]:
    """Default to the 'all' subcommand when none is given: '2brain .' → '2brain all .'."""
    for arg in argv:
        if arg in ("-h", "--help"):
            return argv                       # let argparse print help
        if arg.startswith("-"):
            continue                          # skip leading options
        return argv if arg in commands else ["all", *argv]
    return ["all", *argv]                     # empty / all-flags → still default to 'all'


def _add_repo_argument(parser: argparse.ArgumentParser) -> None:
    """The positional repo path every command takes."""
    parser.add_argument("repo", nargs="?", default="/target-repo", help="Path to the target repository (default: /target-repo)")


def _add_ai_target(parser: argparse.ArgumentParser) -> None:
    """--ai-target, identical on every command that writes integration files."""
    parser.add_argument("--ai-target", choices=AI_TARGETS, help=_AI_TARGET_HELP)


def _add_preset(parser: argparse.ArgumentParser, help_text: str) -> None:
    """--preset; the help text names the env var it overrides, which differs per command."""
    parser.add_argument("--preset", metavar="NAME", help=help_text)


def _add_scope_arguments(parser: argparse.ArgumentParser) -> None:
    """--include / --exclude / --rescope, shared by the commands that document a scope."""
    parser.add_argument("--include", metavar="PATTERNS", help=_INCLUDE_HELP)
    parser.add_argument("--exclude", metavar="PATTERNS", help=_EXCLUDE_HELP)
    parser.add_argument("--rescope", action="store_true", help=_RESCOPE_HELP)


def _add_mirror_vault(parser: argparse.ArgumentParser, what: str) -> None:
    """--mirror-vault / --no-mirror-vault; `what` names the pages being mirrored."""
    parser.add_argument(
        "--mirror-vault",
        action=argparse.BooleanOptionalAction,
        default=None,
        help=f"Mirror {what} into the Obsidian vault. "
             "Default: on when a vault exists at VAULT_PATH; --no-mirror-vault to skip",
    )


def _add_force_all(parser: argparse.ArgumentParser, help_text: str) -> None:
    """--force-all; the help text says what gets rebuilt, which differs per command."""
    parser.add_argument("--force-all", action="store_true", help=help_text)


def _add_dry_run(parser: argparse.ArgumentParser, help_text: str) -> None:
    """--dry-run; the help text says what is reported instead of run."""
    parser.add_argument("--dry-run", action="store_true", help=help_text)


def _add_all_command(subparsers: argparse._SubParsersAction) -> None:
    """The `all` command: every layer in order."""
    parser = subparsers.add_parser("all", help="Run every layer in order: graph + wiki + arch (the default when no COMMAND is given)")
    _add_repo_argument(parser)
    _add_force_all(parser, "Rebuild every layer from scratch (full graph extract, full wiki, full arch re-analysis)")
    _add_preset(parser, "Override the preset for all three layers (e.g. fast, deep)")
    _add_ai_target(parser)
    _add_scope_arguments(parser)
    _add_mirror_vault(parser, "wiki and architecture pages")


def _add_graph_commands(subparsers: argparse._SubParsersAction) -> None:
    """The commands built on existing graph artifacts: graph, check, hook, reindex."""
    graph = subparsers.add_parser("graph", help="Build one layer: graph + execution + memory + index + AI injection")
    _add_repo_argument(graph)
    graph.add_argument("--update", action="store_true", help="Incremental graph update (re-extract changed files only)")
    _add_preset(graph, "Override REPO_PRESET_GRAPH (e.g. fast, deep)")
    _add_ai_target(graph)

    check_parser = subparsers.add_parser("check", help="Check if the graph is stale based on changes since the last generation")
    _add_repo_argument(check_parser)

    hook = subparsers.add_parser("hook", help="Install a post-commit hook that warns when the graph may be stale")
    _add_repo_argument(hook)

    reindex = subparsers.add_parser("reindex", help="Rebuild semantic index, context, and selected AI injection from existing artifacts")
    _add_repo_argument(reindex)
    _add_preset(reindex, "Override REPO_PRESET_GRAPH (e.g. fast, deep)")
    _add_ai_target(reindex)


def _add_memory_commands(subparsers: argparse._SubParsersAction) -> None:
    """The commands that read or write repo memory: query, remember."""
    query = subparsers.add_parser("query", help="Run semantic retrieval over repo artifacts + repo memory")
    _add_repo_argument(query)
    query.add_argument("text", metavar="TEXT", help="Question to run against the semantic index")
    query.add_argument("--top-k", type=int, default=5, metavar="N", help="Number of semantic query matches to return (default: 5)")

    structure = subparsers.add_parser(
        "structure",
        help="Structural lookup over the graph: overview, find WORDS, show REF, path FROM TO (JSON)",
    )
    _add_repo_argument(structure)
    structure.add_argument("action", choices=STRUCTURE_ACTIONS, help="overview | find WORDS... | show REF | path FROM TO")
    structure.add_argument("words", nargs="*", metavar="ARG", help="Words for find, a node id/file path/label for show, two of them for path")
    structure.add_argument("--kind", metavar="KIND", help="find: keep only nodes of this kind (file, function, class, ...)")
    structure.add_argument("--limit", type=int, default=15, metavar="N", help="find: maximum matches (default: 15)")
    structure.add_argument("--pretty", action="store_true", help="Indent the JSON for reading")

    remember = subparsers.add_parser("remember", help="Persist a durable repository memory entry")
    _add_repo_argument(remember)
    remember.add_argument("text", metavar="TEXT", help="Memory entry to persist")
    remember.add_argument("--kind", choices=["fact", "decision", "runbook"], default="fact", help="Memory type (default: fact)")
    remember.add_argument("--source", default="manual", metavar="SOURCE", help="Memory source label (default: manual)")
    _add_preset(remember, "Override REPO_PRESET_GRAPH (e.g. fast, deep)")
    _add_ai_target(remember)


# Commands only the wrapper scripts call. They are real parser commands but never
# something a user types, so the wrappers' command lists leave them out.
INTERNAL_COMMANDS = frozenset({"map-fetch"})


def _add_map_command(subparsers: argparse._SubParsersAction) -> None:
    """The opt-in visual map command."""
    map_parser = subparsers.add_parser(
        "map",
        help=f"Build a visual map ({config.MAP_DIR}/index.html) with Floorplan; fetches pinned third-party code, opt-in",
    )
    _add_repo_argument(map_parser)
    # Internal: the wrapper runs this first, in the only container that has network.
    subparsers.add_parser("map-fetch", help=argparse.SUPPRESS)


def _add_llm_layer_commands(subparsers: argparse._SubParsersAction) -> None:
    """The layers that call an LLM on their own: wiki, arch."""
    out = config.OUT_DIR
    wiki = subparsers.add_parser("wiki", help=f"Generate/update both wiki tiers ({out}/llm-wiki/ per-file + {out}/modules/ per-directory) incrementally via LLM")
    _add_repo_argument(wiki)
    wiki.add_argument("files", nargs="*", metavar="FILE", help="Optional explicit files to regenerate (plus their graph neighbors)")
    _add_force_all(wiki, "Full rebuild, ignoring cache and baseline")
    _add_dry_run(wiki, "List pages that would regenerate, without calling the LLM")
    _add_scope_arguments(wiki)
    _add_mirror_vault(wiki, "wiki pages (Projects/<repo-name>/Generated)")
    _add_preset(wiki, "Override REPO_PRESET_WIKI (e.g. fast, deep)")
    _add_ai_target(wiki)

    arch = subparsers.add_parser("arch", help=f"Generate/update the architecture layer ({out}/arch/): component pages + Mermaid diagrams via CodeBoarding")
    _add_repo_argument(arch)
    _add_force_all(arch, "Full re-analysis, ignoring the CodeBoarding incremental baseline")
    _add_dry_run(arch, "Report whether a full or incremental run would happen, without calling the LLM")
    _add_mirror_vault(arch, "architecture pages (Projects/<repo-name>/Generated/Architecture)")
    _add_preset(arch, "Override REPO_PRESET_ARCH (e.g. fast, deep)")
    _add_ai_target(arch)


def _build_parser() -> tuple[argparse.ArgumentParser, tuple[str, ...]]:
    """The CLI parser and the subcommand names it defines (the single source for both)."""
    parser = argparse.ArgumentParser(
        prog="2brain",
        description="Generate and query repository intelligence artifacts with 2brain",
    )
    subparsers = parser.add_subparsers(dest="command", required=True, metavar="COMMAND")
    _add_all_command(subparsers)
    _add_graph_commands(subparsers)
    _add_memory_commands(subparsers)
    _add_llm_layer_commands(subparsers)
    _add_map_command(subparsers)
    return parser, tuple(subparsers.choices)


def main() -> None:
    """Parse the command line, run the chosen command, and exit with its code."""
    parser, commands = _build_parser()
    args = parser.parse_args(_with_default_command(sys.argv[1:], commands))

    # `map-fetch` has no repo; every other command does.
    repo = getattr(args, "repo", None)
    if repo is not None and not Path(repo).is_dir():
        die(f"not a directory: {repo}")

    # Commands raise UserError for anything the user should read about; this is the one place it becomes an exit.
    try:
        code = _HANDLERS[args.command](args)
    except UserError as exc:
        die(str(exc))
    sys.exit(code)


if __name__ == "__main__":
    main()
