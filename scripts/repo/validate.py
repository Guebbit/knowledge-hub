"""
Validate a generated wiki page against what we already know, by name.

WHY: small local models drift from the page template and invent symbols. A
validator that names each error, with the closest real answer, lets the model
fix only those errors in one more round instead of us regenerating blind.

All checks are pure and run on data the wiki already holds:
- the page text
- the source file's content
- the graph neighbors listed in the prompt
- the repo's file list

Only kinds in `CheckKind` exist. Callers decide which kinds are enforced, so a
check can ship in the report before it is trusted to burn an LLM call.
"""

from __future__ import annotations

import difflib
import re
from collections.abc import Iterable
from dataclasses import dataclass
from enum import Enum
from pathlib import PurePosixPath

# Sections the page prompt demands, in order. `## Notes` is optional.
_REQUIRED_SECTIONS = ("Purpose", "Key elements", "Relationships")

# A section body shorter than this (stripped) is treated as empty.
_MIN_SECTION_CHARS = 12

# difflib cutoff: 0.6 is the stdlib default, loose enough to catch typos and
# near-misses without suggesting unrelated names.
_SUGGESTION_CUTOFF = 0.6

_SECTION_HEADING = re.compile(r"^## +(.+?) *$", re.MULTILINE)
_BACKTICKED = re.compile(r"`([^`\n]+)`")
# `name`, `Cls.method`, `fn()`, `fn(a, b)`: the name part is what must exist.
_SYMBOL_SPAN = re.compile(r"^([A-Za-z_$][\w$]*(?:\.[A-Za-z_$][\w$]*)*)(?:\(.*\))?$")
_IDENTIFIER = re.compile(r"[A-Za-z_$][\w$]*")
# Anything path-shaped: a directory-ish prefix and a dotted extension.
_PATH_LIKE = re.compile(r"[\w@./-]+\.[A-Za-z0-9]+")
# URLs and globs name things that are not repo files, so they are cut out
# before path-shaped words are collected (`src/*/x.ts` would otherwise leave `x.ts`).
_NOT_A_REPO_PATH = re.compile(r"\S*://\S*|\S*[*{<]\S*")


class CheckKind(Enum):
    """Which check raised a problem."""

    STRUCTURE = "structure"
    SYMBOL = "symbol"
    RELATIONSHIP = "relationship"
    PATH = "path"
    EMPTY_SECTION = "empty-section"


@dataclass(frozen=True)
class Problem:
    """One thing wrong with a page, named, with the closest real answer if known."""

    kind: CheckKind
    where: str
    message: str
    suggestion: str | None = None


@dataclass(frozen=True)
class KnownFiles:
    """The repo's file list as the wiki knows it, indexed once for every page check.

    Built from the dependency graph's files, so it is only as complete as the
    graph. A real file the graph never saw (a gitignored generated file, a
    config the extractors skip) reads as unknown: the check can wrongly flag it,
    and the correction round then costs one extra call.
    """

    paths: frozenset[str]
    basenames: frozenset[str]
    extensions: frozenset[str]

    @classmethod
    def from_paths(cls, paths: Iterable[str]) -> KnownFiles:
        """Index `paths` (repo-relative, posix) by full path, basename and extension."""
        listed = frozenset(paths)
        names = {PurePosixPath(p).name for p in listed}
        return cls(listed, frozenset(names), frozenset(PurePosixPath(p).suffix for p in listed))


def _sections(text: str) -> dict[str, str]:
    """Section title → body, for every `## ` heading in the page."""
    matches = list(_SECTION_HEADING.finditer(text))
    found: dict[str, str] = {}
    for index, match in enumerate(matches):
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        found[match.group(1)] = text[match.end() : end]
    return found


def _closest(word: str, options: set[str]) -> str | None:
    """Best near-match for `word` among `options`, or None."""
    matches = difflib.get_close_matches(word, sorted(options), n=1, cutoff=_SUGGESTION_CUTOFF)
    return matches[0] if matches else None


def check_structure(text: str, rel_path: str) -> list[Problem]:
    """Title, required sections, no preamble, no whole-page code fence."""
    problems: list[Problem] = []
    stripped = text.strip()
    if stripped.startswith("```"):
        problems.append(Problem(CheckKind.STRUCTURE, "page", "The whole page is wrapped in a code fence; output plain Markdown."))
        return problems
    first = stripped.splitlines()[0] if stripped else ""
    if first != f"# {rel_path}":
        problems.append(
            Problem(CheckKind.STRUCTURE, "title", f"The page must start with exactly `# {rel_path}`, with nothing before it.")
        )
    present = _sections(text)
    problems.extend(
        Problem(CheckKind.STRUCTURE, section, f"Missing the `## {section}` section.")
        for section in _REQUIRED_SECTIONS
        if section not in present
    )
    return problems


def _symbol_names(section: str) -> list[str]:
    """Dotted names from the backticked spans of a section that look like code symbols."""
    names: list[str] = []
    for span in _BACKTICKED.findall(section):
        match = _SYMBOL_SPAN.match(span.strip())
        if match:
            names.append(match.group(1))
    return names


def check_symbols(text: str, content: str) -> list[Problem]:
    """Every symbol named in `## Key elements` must appear in the file content."""
    section = _sections(text).get("Key elements", "")
    known = set(_IDENTIFIER.findall(content))
    problems: list[Problem] = []
    for name in dict.fromkeys(_symbol_names(section)):
        missing = [part for part in name.split(".") if part not in known]
        if missing:
            problems.append(
                Problem(
                    CheckKind.SYMBOL,
                    "Key elements",
                    f"`{name}` does not appear in the file.",
                    _closest(missing[0], known),
                )
            )
    return problems


def _mentioned_paths(section: str) -> list[str]:
    """Path-shaped words in a section, de-duplicated, in order."""
    return list(dict.fromkeys(_PATH_LIKE.findall(section)))


def _is_known_path(path: str, allowed: set[str]) -> bool:
    """True when `path` equals an allowed path or is its basename.

    The basename allowance is only ever against the neighbours handed in (a
    handful of files), never the whole repo: a bare `loader.ts` naming a listed
    neighbour is unambiguous, while a mangled directory prefix is not.
    """
    return path in allowed or any(PurePosixPath(a).name == path for a in allowed)


def check_relationships(text: str, rel_path: str, neighbors: set[str]) -> list[Problem]:
    """Every file named in `## Relationships` must be a graph neighbor (or the file itself)."""
    section = _sections(text).get("Relationships", "")
    allowed = neighbors | {rel_path}
    return [
        Problem(
            CheckKind.RELATIONSHIP,
            "Relationships",
            f"`{path}` is not one of this file's graph neighbors.",
            _closest(path, allowed),
        )
        for path in _mentioned_paths(section)
        if not _is_known_path(path, allowed)
    ]


def _suggest_path(path: str, known: KnownFiles) -> str | None:
    """The real file a dead path most likely meant.

    A real file with the same name wins whatever its directory (that is what a
    mangled prefix looks like); otherwise fall back to the usual near-match.
    """
    name = PurePosixPath(path).name
    same_name = sorted(p for p in known.paths if PurePosixPath(p).name == name)
    if same_name:
        return difflib.get_close_matches(path, same_name, n=1, cutoff=0.0)[0]
    return _closest(path, set(known.paths))


def _existing_path(path: str, known: KnownFiles) -> bool:
    """True when `path` is a repo file, or has no directory part and some repo file has that name.

    A path with a directory part must match exactly: mangled prefixes are the
    dead paths this check exists for. A bare name is ambiguous across directories
    and is only flagged when no file anywhere carries it.
    """
    clean = path.removeprefix("./")
    if "/" in clean:
        return clean in known.paths
    return clean in known.basenames


def _repo_looking_paths(section: str, known: KnownFiles) -> list[str]:
    """Path-shaped words that could be repo files: known extension, no URL or glob."""
    cleaned = _NOT_A_REPO_PATH.sub(" ", section)
    return [p for p in _mentioned_paths(cleaned) if PurePosixPath(p).suffix in known.extensions]


def check_paths(text: str, known: KnownFiles) -> list[Problem]:
    """Every repo-looking path in any section but `## Relationships` must be a real repo file.

    Relationships is skipped because `check_relationships` already holds it to
    the stricter neighbour list; reporting both would double-count one slip.
    """
    problems: list[Problem] = []
    for title, body in _sections(text).items():
        if title == "Relationships":
            continue
        problems.extend(
            Problem(CheckKind.PATH, title, f"`{path}` is not a file in this repository.", _suggest_path(path, known))
            for path in _repo_looking_paths(body, known)
            if not _existing_path(path, known)
        )
    return problems


def check_empty_sections(text: str) -> list[Problem]:
    """Required sections that exist but say next to nothing."""
    present = _sections(text)
    return [
        Problem(CheckKind.EMPTY_SECTION, section, f"The `## {section}` section is empty.")
        for section in _REQUIRED_SECTIONS
        if section in present and len(present[section].strip()) < _MIN_SECTION_CHARS
    ]


def validate_page(text: str, rel_path: str, content: str, neighbors: set[str], known: KnownFiles) -> list[Problem]:
    """All problems with a generated page; empty when it is good.

    A structurally broken page skips the content checks: with no recognisable
    sections they would only repeat the structural complaint.
    """
    structure = check_structure(text, rel_path)
    if structure:
        return structure
    return [
        *check_symbols(text, content),
        *check_relationships(text, rel_path, neighbors),
        *check_paths(text, known),
        *check_empty_sections(text),
    ]


def format_problems(problems: list[Problem]) -> str:
    """The correction request: one line per problem, with the suggestion when there is one."""
    lines = []
    for problem in problems:
        hint = f" Did you mean `{problem.suggestion}`?" if problem.suggestion else ""
        lines.append(f"- [{problem.where}] {problem.message}{hint}")
    return "\n".join(lines)


def correction_prompt(original_prompt: str, answer: str, problems: list[Problem]) -> str:
    """The original prompt, the model's answer, and only the problems to fix."""
    return (
        f"{original_prompt}\n\n"
        f"Your previous answer was:\n\n{answer}\n\n"
        f"It has these problems:\n{format_problems(problems)}\n\n"
        "Rewrite the complete page, fixing only these problems. "
        "Output ONLY the Markdown page."
    )
