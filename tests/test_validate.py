"""Tests for repo.validate and the correction loop it drives in llm_wiki."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from repo import llm_wiki
from repo.validate import (
    CheckKind,
    check_empty_sections,
    check_relationships,
    check_structure,
    check_symbols,
    correction_prompt,
    format_problems,
    validate_page,
)
from shared import config
from shared.providers import LlmTarget

_CONTENT = "export function parseConfig(raw) {\n  return loadFile(raw)\n}\n"
_NEIGHBORS = {"src/loader.ts", "src/util/paths.ts"}


def _page(key_elements: str = "- `parseConfig` reads config", relationships: str = "Calls `src/loader.ts`.") -> str:
    return (
        "# src/a.ts\n\n## Purpose\nParses the configuration file.\n\n"
        f"## Key elements\n{key_elements}\n\n## Relationships\n{relationships}\n"
    )


class TestStructure:
    def test_good_page_has_no_problems(self):
        assert check_structure(_page(), "src/a.ts") == []

    def test_wrong_title(self):
        problems = check_structure(_page().replace("# src/a.ts", "# a.ts"), "src/a.ts")
        assert [p.where for p in problems] == ["title"]

    def test_preamble_before_the_title(self):
        problems = check_structure("Sure! Here is the page:\n" + _page(), "src/a.ts")
        assert [p.where for p in problems] == ["title"]

    def test_whole_page_in_a_code_fence(self):
        problems = check_structure("```markdown\n" + _page() + "```\n", "src/a.ts")
        assert [p.where for p in problems] == ["page"]

    def test_missing_section(self):
        problems = check_structure(_page().replace("## Relationships", "## Links"), "src/a.ts")
        assert [p.where for p in problems] == ["Relationships"]

    def test_notes_section_is_optional(self):
        assert check_structure(_page() + "\n## Notes\nSomething.\n", "src/a.ts") == []


class TestSymbols:
    def test_known_symbol_passes(self):
        assert check_symbols(_page(), _CONTENT) == []

    def test_call_syntax_is_reduced_to_the_name(self):
        assert check_symbols(_page("- `parseConfig(raw)` reads config"), _CONTENT) == []

    def test_unknown_symbol_is_named_with_a_suggestion(self):
        problems = check_symbols(_page("- `parseConfg` reads config"), _CONTENT)
        assert len(problems) == 1
        assert problems[0].kind is CheckKind.SYMBOL
        assert "parseConfg" in problems[0].message
        assert problems[0].suggestion == "parseConfig"

    def test_unknown_symbol_with_nothing_close_has_no_suggestion(self):
        problems = check_symbols(_page("- `zzzzzzzz` does things"), _CONTENT)
        assert problems[0].suggestion is None

    def test_dotted_name_checks_each_part(self):
        assert check_symbols(_page("- `Config.parseConfig`"), _CONTENT)[0].message.startswith("`Config.parseConfig`")

    def test_prose_in_backticks_is_not_a_symbol(self):
        assert check_symbols(_page("- uses `a plain phrase` here"), _CONTENT) == []

    def test_only_key_elements_is_checked(self):
        page = _page(relationships="Mentions `inventedThing` in passing.")
        assert check_symbols(page, _CONTENT) == []


class TestRelationships:
    def test_known_neighbor_passes(self):
        assert check_relationships(_page(), "src/a.ts", _NEIGHBORS) == []

    def test_basename_of_a_neighbor_passes(self):
        assert check_relationships(_page(relationships="Calls `loader.ts`."), "src/a.ts", _NEIGHBORS) == []

    def test_invented_file_is_named_with_the_closest_neighbor(self):
        problems = check_relationships(_page(relationships="Calls `src/loaders.ts`."), "src/a.ts", _NEIGHBORS)
        assert problems[0].suggestion == "src/loader.ts"


class TestEmptySections:
    def test_empty_section_is_reported(self):
        page = _page().replace("Parses the configuration file.", "TBD")
        assert [p.where for p in check_empty_sections(page)] == ["Purpose"]


class TestValidatePage:
    def test_good_page(self):
        assert validate_page(_page(), "src/a.ts", _CONTENT, _NEIGHBORS) == []

    def test_broken_structure_skips_content_checks(self):
        problems = validate_page("just text", "src/a.ts", _CONTENT, _NEIGHBORS)
        assert {p.kind for p in problems} == {CheckKind.STRUCTURE}


class TestFormatting:
    def test_problem_line_carries_the_suggestion(self):
        problems = check_symbols(_page("- `parseConfg`"), _CONTENT)
        assert "Did you mean `parseConfig`?" in format_problems(problems)

    def test_correction_prompt_has_prompt_answer_and_only_the_problems(self):
        problems = check_symbols(_page("- `parseConfg`"), _CONTENT)
        text = correction_prompt("ORIGINAL", "MY ANSWER", problems)
        assert text.startswith("ORIGINAL") and "MY ANSWER" in text and "parseConfg" in text


_TARGET = LlmTarget("test", "model-a")


class ScriptedLlm:
    """Replies from a script, one per call; the last reply repeats."""

    def __init__(self, *replies: str) -> None:
        self.replies = list(replies)
        self.prompts: list[str] = []

    def __call__(self, prompt: str, target: LlmTarget):
        self.prompts.append(prompt)
        index = min(len(self.prompts), len(self.replies)) - 1
        return self.replies[index], target


@pytest.fixture
def one_file_repo(tmp_path: Path) -> Path:
    (tmp_path / "src").mkdir()
    (tmp_path / "src/a.ts").write_text(_CONTENT)
    graph = tmp_path / config.GRAPH_JSON
    graph.parent.mkdir(parents=True, exist_ok=True)
    graph.write_text(json.dumps({"nodes": [{"id": "a", "source_file": "src/a.ts"}], "edges": []}))
    return tmp_path


def _page_calls(llm: ScriptedLlm) -> int:
    """LLM calls that were about the page, not the overview."""
    return sum("wiki page for the file" in prompt for prompt in llm.prompts)


def _run(repo: Path, llm: ScriptedLlm, monkeypatch):
    monkeypatch.setattr(llm_wiki, "call_llm", llm)
    return llm_wiki.generate(str(repo), _TARGET, changed_files=None)


class TestCorrectionLoop:
    def test_good_page_costs_no_extra_call(self, one_file_repo, monkeypatch):
        llm = ScriptedLlm(_page())
        summary = _run(one_file_repo, llm, monkeypatch)
        assert _page_calls(llm) == 1
        assert summary.counts.corrected == 0 and summary.counts.unresolved == 0

    def test_bad_symbol_gets_exactly_one_correction_naming_the_closest(self, one_file_repo, monkeypatch):
        llm = ScriptedLlm(_page("- `parseConfg` reads config"), _page())
        summary = _run(one_file_repo, llm, monkeypatch)

        assert _page_calls(llm) == 2
        assert "Did you mean `parseConfig`?" in llm.prompts[1]
        assert summary.counts.corrected == 1 and summary.counts.unresolved == 0
        written = (one_file_repo / config.LLM_WIKI_DIR / "src/a.ts.md").read_text()
        assert "parseConfg" not in written

    def test_second_failure_is_kept_with_a_warning_and_no_third_call(self, one_file_repo, monkeypatch, capsys):
        llm = ScriptedLlm(_page("- `parseConfg`"))
        summary = _run(one_file_repo, llm, monkeypatch)

        assert _page_calls(llm) == 2
        assert summary.counts.unresolved == 1
        assert "src/a.ts still has problems" in capsys.readouterr().out
        assert (one_file_repo / config.LLM_WIKI_DIR / "src/a.ts.md").is_file()

    def test_relationship_problems_are_not_enforced_yet(self, one_file_repo, monkeypatch):
        llm = ScriptedLlm(_page(relationships="Calls `src/invented.ts`."))
        _run(one_file_repo, llm, monkeypatch)
        assert _page_calls(llm) == 1
