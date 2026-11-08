"""
The closing run summary: labelled lines collected while the layers run, printed once.

A full run emits hundreds of progress lines across three layers; without a closing
block the only way to learn what actually happened is to scroll back through all
of it.
"""

from __future__ import annotations

import time

from shared.progress import format_duration

# Lines recorded so far, in call order. Cleared once printed.
_SUMMARY: list[tuple[str, str]] = []

# Process start, for the closing "Elapsed" line.
_RUN_START = time.monotonic()


def record(label: str, value: str) -> None:
    """Add a labelled line to the closing summary."""
    _SUMMARY.append((label, value))


def print_summary(title: str) -> None:
    """Print the accumulated run summary as a single readable block, then clear it."""
    if not _SUMMARY:
        return
    record("Elapsed", format_duration(time.monotonic() - _RUN_START))
    width = max(len(label) for label, _ in _SUMMARY)
    body = [f"  {label.ljust(width)}   {value}" for label, value in _SUMMARY]
    rule = "─" * max(len(title) + 2, *(len(line) for line in body))
    print("")
    print(rule)
    print(f"  {title}")
    print(rule)
    for line in body:
        print(line)
    print(rule)
    _SUMMARY.clear()
