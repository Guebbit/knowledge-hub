"""Unique component names for CodeBoarding's analysis tree.

CodeBoarding uses names as unique keys (page filenames, Mermaid ids, relation
lookup), so a repeated LLM-chosen name crashed `render_docs()`. These tests pin
the pure logic of the patch (patches/codeboarding/unique_names.py).
"""

from __future__ import annotations

from types import SimpleNamespace

from unique_names import colliding_names, enforce_unique_names, name_key


def _comp(component_id: str, name: str) -> SimpleNamespace:
    """A stand-in for CodeBoarding's Component."""
    return SimpleNamespace(component_id=component_id, name=name)


def _analysis(components: list, relations: list | None = None) -> SimpleNamespace:
    """A stand-in for CodeBoarding's AnalysisInsights."""
    return SimpleNamespace(components=components, components_relations=relations or [])


def _relation(src: SimpleNamespace, dst: SimpleNamespace) -> SimpleNamespace:
    """A relation whose names mirror the components' current names."""
    return SimpleNamespace(
        src_id=src.component_id, dst_id=dst.component_id, src_name=src.name, dst_name=dst.name
    )


class TestEnforceUniqueNames:
    """`enforce_unique_names` renames in place, ancestors keep their name."""

    def test_child_reusing_parent_name_is_renamed(self):
        parent, child = _comp("5", "Personas & Guarantees"), _comp("5.2", "Personas & Guarantees")
        root = _analysis([parent])
        assert enforce_unique_names(root, {"5": _analysis([child])}) == 1
        assert parent.name == "Personas & Guarantees"
        assert child.name == "Personas & Guarantees (5.2)"

    def test_sibling_duplicates_keep_the_first(self):
        first, second = _comp("1", "Runner"), _comp("2", "Runner")
        enforce_unique_names(_analysis([first, second]), {})
        assert (first.name, second.name) == ("Runner", "Runner (2)")

    def test_collision_is_by_sanitized_casefolded_key(self):
        a, b = _comp("1", "Seed & Flow"), _comp("2", "seed flow")
        enforce_unique_names(_analysis([a, b]), {})
        assert name_key(a.name) != name_key(b.name)
        assert b.name == "seed flow (2)"

    def test_root_page_name_is_reserved(self):
        comp = _comp("1", "Overview")
        enforce_unique_names(_analysis([comp]), {})
        assert comp.name == "Overview (1)"

    def test_ancestors_win_over_deeper_components_across_branches(self):
        top_a, top_b = _comp("1", "A"), _comp("2", "Shared")
        deep = _comp("1.1", "Shared")
        enforce_unique_names(_analysis([top_a, top_b]), {"1": _analysis([deep])})
        assert top_b.name == "Shared"
        assert deep.name == "Shared (1.1)"

    def test_is_idempotent(self):
        parent, child = _comp("5", "X"), _comp("5.2", "X")
        root, subs = _analysis([parent]), {"5": _analysis([child])}
        enforce_unique_names(root, subs)
        assert enforce_unique_names(root, subs) == 0
        assert child.name == "X (5.2)"

    def test_unique_tree_is_untouched(self):
        a, b = _comp("1", "A"), _comp("2", "B")
        assert enforce_unique_names(_analysis([a, b]), {}) == 0
        assert (a.name, b.name) == ("A", "B")

    def test_relation_names_follow_the_renamed_component(self):
        parent, child, other = _comp("5", "X"), _comp("5.2", "X"), _comp("6", "Y")
        root = _analysis([parent, other])
        sub = _analysis([child], [_relation(child, other)])
        root.components_relations = [_relation(child, other)]
        enforce_unique_names(root, {"5": sub})
        assert root.components_relations[0].src_name == "X (5.2)"
        assert sub.components_relations[0].src_name == "X (5.2)"
        assert root.components_relations[0].dst_name == "Y"


class TestCollidingNames:
    """`colliding_names` is what the details-agent validator reports to the model."""

    def test_flags_parent_name_reuse(self):
        assert colliding_names(["A", "Parent"], "parent") == ["Parent"]

    def test_flags_repeated_sibling(self):
        assert colliding_names(["A", "B", "a"], None) == ["a"]

    def test_clean_names_pass(self):
        assert colliding_names(["A", "B"], "P") == []
