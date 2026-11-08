"""Tests for repo.signature: what counts as a change to a file's public shape."""

from __future__ import annotations

from repo.signature import Declaration, content_hash, signature_of

_SOURCE = """\
/** Adds two numbers. */
export function add(a: number, b: number): number {
  return a + b
}

export function sub(a: number, b: number): number {
  return a - b
}
"""

_DECLARATIONS = [Declaration("add()", 2), Declaration("sub()", 6)]


def _sig(text: str, declarations: list[Declaration] = _DECLARATIONS) -> str:
    return signature_of(text, declarations)


class TestSignatureOf:
    def test_is_stable(self):
        assert _sig(_SOURCE) == _sig(_SOURCE)

    def test_body_edit_keeps_the_signature(self):
        assert _sig(_SOURCE.replace("a + b", "b + a")) == _sig(_SOURCE)

    def test_body_edit_that_shifts_later_lines_keeps_the_signature(self):
        longer = _SOURCE.replace("  return a + b\n", "  const x = a\n  const y = b\n  return x + y\n")
        moved = [Declaration("add()", 2), Declaration("sub()", 8)]
        assert _sig(longer, moved) == _sig(_SOURCE)

    def test_parameter_change_changes_the_signature(self):
        assert _sig(_SOURCE.replace("add(a: number,", "add(a: string,")) != _sig(_SOURCE)

    def test_return_type_change_changes_the_signature(self):
        assert _sig(_SOURCE.replace("sub(a: number, b: number): number", "sub(a: number, b: number): bigint")) != _sig(_SOURCE)

    def test_doc_comment_change_changes_the_signature(self):
        assert _sig(_SOURCE.replace("Adds two numbers.", "Sums.")) != _sig(_SOURCE)

    def test_renamed_definition_changes_the_signature(self):
        renamed = _SOURCE.replace("add", "plus")
        assert _sig(renamed, [Declaration("plus()", 2), Declaration("sub()", 6)]) != _sig(_SOURCE)

    def test_added_definition_changes_the_signature(self):
        extra = _SOURCE + "export function mul() {}\n"
        assert _sig(extra, [*_DECLARATIONS, Declaration("mul()", 9)]) != _sig(_SOURCE)

    def test_order_of_declarations_does_not_matter(self):
        assert _sig(_SOURCE, list(reversed(_DECLARATIONS))) == _sig(_SOURCE)

    def test_comment_block_stops_at_a_blank_line(self):
        detached = "// header\n\nfunction run() {}\n"
        attached = "// other header\n\nfunction run() {}\n"
        declarations = [Declaration("run()", 3)]
        assert signature_of(detached, declarations) == signature_of(attached, declarations)


class TestFallbackToContentHash:
    def test_no_declarations(self):
        assert _sig(_SOURCE, []) == content_hash(_SOURCE)

    def test_any_edit_changes_it_when_there_are_no_declarations(self):
        assert _sig(_SOURCE.replace("a + b", "b + a"), []) != _sig(_SOURCE, [])

    def test_line_pointing_at_unrelated_text(self):
        """A stale graph: the line no longer holds the declared name."""
        assert _sig(_SOURCE, [Declaration("add()", 7)]) == content_hash(_SOURCE)

    def test_line_past_the_end_of_the_file(self):
        assert _sig(_SOURCE, [Declaration("add()", 99)]) == content_hash(_SOURCE)

    def test_label_with_no_identifier(self):
        assert _sig(_SOURCE, [Declaration("()", 2)]) == content_hash(_SOURCE)
