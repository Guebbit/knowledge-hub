"""
Signature fingerprints: the "public shape" of a source file.

WHY: a wiki page costs one LLM call. Editing a function body does not change
what the page says, so that edit should cost nothing. The content hash cannot
tell the difference; the signature can.

WHAT GOES IN, per declaration graphify found in the file:
- its label (the name)
- the stripped text of its declaration line
- the contiguous comment block directly above it

The line NUMBER is never hashed. Body edits shift it.

KNOWN GAPS (accepted, a signature edit in these spots is missed):
- parameters or types on a continuation line of a multi-line signature
- fields inside an interface / type body
- docstrings that sit BELOW the declaration (Python)

FALLBACK: when the graph gives nothing trustworthy for the file, the signature
IS the content hash. Then every edit looks like a signature change, which is
today's behaviour. Never guess.

Pure: no file, git or graph I/O here. The caller supplies the text and nodes.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass

# Line prefixes that mark a comment line, walking upward from a declaration.
_COMMENT_PREFIXES = ("/**", "*/", "*", "//", "#")

# First identifier inside a label: `.run()` → run, `Foo class` → Foo.
_IDENTIFIER = re.compile(r"[A-Za-z_$][\w$]*")

# Separates the per-declaration parts, so two parts cannot merge into a third.
_PART_SEPARATOR = "\n\x00\n"


@dataclass(frozen=True)
class Declaration:
    """One definition graphify found: its name and the 1-based line it starts on."""

    label: str
    line: int


def content_hash(text: str) -> str:
    """Hash of the whole text. Also the signature when no declarations can be trusted."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _label_core(label: str) -> str:
    """The identifier a declaration line must contain for the label to be believed."""
    match = _IDENTIFIER.search(label)
    return match.group(0) if match else ""


def _comment_block(lines: list[str], line: int) -> list[str]:
    """Contiguous comment lines directly above a 1-based line, top to bottom."""
    block: list[str] = []
    index = line - 2
    while index >= 0 and lines[index].strip().startswith(_COMMENT_PREFIXES):
        block.append(lines[index].strip())
        index -= 1
    block.reverse()
    return block


def _declaration_part(lines: list[str], declaration: Declaration) -> str | None:
    """Hashable text for one declaration, or None when the graph does not match the file.

    None is the staleness tripwire: a line number that now points at unrelated
    text means the graph is older than the file.
    """
    if not 1 <= declaration.line <= len(lines):
        return None
    text = lines[declaration.line - 1].strip()
    core = _label_core(declaration.label)
    if not core or core not in text:
        return None
    comments = _comment_block(lines, declaration.line)
    return "\n".join([declaration.label, *comments, text])


def signature_of(text: str, declarations: list[Declaration]) -> str:
    """Stable hash of the file's public shape; the content hash when that is not knowable."""
    if not declarations:
        return content_hash(text)
    lines = text.splitlines()
    parts = [_declaration_part(lines, declaration) for declaration in declarations]
    if any(part is None for part in parts):
        return content_hash(text)
    return content_hash(_PART_SEPARATOR.join(sorted(p for p in parts if p is not None)))
