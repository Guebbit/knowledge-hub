"""Tests for repo.validate and the correction loop it drives in llm_wiki."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from repo import llm_wiki
from repo.validate import (
    CheckKind,
    KnownFiles,
    check_empty_sections,
    check_paths,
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
_KNOWN = KnownFiles.from_paths(
    {"src/a.ts", "src/loader.ts", "src/util/paths.ts", "src/modules/x/tests/x.test.ts", "package.json"}
)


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


def _notes(text: str) -> str:
    """A page whose `## Notes` section holds `text`."""
    return _page() + f"\n## Notes\n{text}\n"


class TestPaths:
    def test_real_path_passes(self):
        assert check_paths(_notes("See `src/util/paths.ts`."), _KNOWN) == []

    def test_mangled_directory_prefix_is_flagged_with_the_closest_real_path(self):
        problems = check_paths(_notes("Tested in `tests/integration/x.test.ts`."), _KNOWN)
        assert [p.kind for p in problems] == [CheckKind.PATH]
        assert problems[0].where == "Notes"
        assert problems[0].suggestion == "src/modules/x/tests/x.test.ts"

    def test_path_in_any_section_is_checked(self):
        page = _page(key_elements="- `parseConfig` reads `src/gone/config.ts`")
        assert [p.where for p in check_paths(page, _KNOWN)] == ["Key elements"]

    def test_relationships_is_left_to_the_neighbor_check(self):
        page = _page(relationships="Calls `src/invented.ts`.")
        assert check_paths(page, _KNOWN) == []

    def test_a_bare_name_passes_when_any_repo_file_has_it(self):
        assert check_paths(_notes("Configured in `package.json`."), _KNOWN) == []

    def test_a_bare_name_nobody_has_is_flagged(self):
        assert [p.kind for p in check_paths(_notes("Reads `missing.ts`."), _KNOWN)] == [CheckKind.PATH]

    def test_a_directory_prefix_on_a_bare_name_is_not_forgiven(self):
        assert check_paths(_notes("Reads `wrong/loader.ts`."), _KNOWN) != []

    def test_dotted_code_names_urls_and_globs_are_not_paths(self):
        text = "Uses `os.path`, `self.state`, https://example.com/a.ts and `src/*/foo.ts`."
        assert check_paths(_notes(text), _KNOWN) == []


class TestEmptySections:
    def test_empty_section_is_reported(self):
        page = _page().replace("Parses the configuration file.", "TBD")
        assert [p.where for p in check_empty_sections(page)] == ["Purpose"]


class TestValidatePage:
    def test_good_page(self):
        assert validate_page(_page(), "src/a.ts", _CONTENT, _NEIGHBORS, _KNOWN) == []

    def test_broken_structure_skips_content_checks(self):
        problems = validate_page("just text", "src/a.ts", _CONTENT, _NEIGHBORS, _KNOWN)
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

# The one-file fixture graph has no neighbors, so a good page there names none.
_STANDALONE = "Standalone: it uses no other files."


def _fixture_page(key_elements: str = "- `parseConfig` reads config", relationships: str = _STANDALONE) -> str:
    """A page that is valid for the one-file fixture graph (no neighbors to name)."""
    return _page(key_elements, relationships)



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
    return llm_wiki.generate(str(repo), _TARGET)


class TestCorrectionLoop:
    def test_good_page_costs_no_extra_call(self, one_file_repo, monkeypatch):
        llm = ScriptedLlm(_fixture_page())
        summary = _run(one_file_repo, llm, monkeypatch)
        assert _page_calls(llm) == 1
        assert summary.counts.corrected == 0 and summary.counts.unresolved == 0

    def test_bad_symbol_gets_exactly_one_correction_naming_the_closest(self, one_file_repo, monkeypatch):
        llm = ScriptedLlm(_fixture_page("- `parseConfg` reads config"), _fixture_page())
        summary = _run(one_file_repo, llm, monkeypatch)

        assert _page_calls(llm) == 2
        assert "Did you mean `parseConfig`?" in llm.prompts[1]
        assert summary.counts.corrected == 1 and summary.counts.unresolved == 0
        written = (one_file_repo / config.LLM_WIKI_DIR / "src/a.ts.md").read_text()
        assert "parseConfg" not in written

    def test_second_failure_is_kept_with_a_warning_and_no_third_call(self, one_file_repo, monkeypatch, capsys):
        llm = ScriptedLlm(_fixture_page("- `parseConfg`"))
        summary = _run(one_file_repo, llm, monkeypatch)

        assert _page_calls(llm) == 2
        assert summary.counts.unresolved == 1
        assert "src/a.ts still has problems" in capsys.readouterr().out
        assert (one_file_repo / config.LLM_WIKI_DIR / "src/a.ts.md").is_file()

    def test_invented_relationship_gets_a_correction_round(self, one_file_repo, monkeypatch):
        llm = ScriptedLlm(_fixture_page(relationships="Calls `src/invented.ts`."), _fixture_page(relationships=_STANDALONE))
        summary = _run(one_file_repo, llm, monkeypatch)

        assert _page_calls(llm) == 2
        assert summary.counts.corrected == 1 and summary.counts.unresolved == 0

    def test_empty_section_gets_a_correction_round(self, one_file_repo, monkeypatch):
        llm = ScriptedLlm(_fixture_page(relationships=""), _fixture_page())
        summary = _run(one_file_repo, llm, monkeypatch)

        assert _page_calls(llm) == 2
        assert summary.counts.corrected == 1


class TestCheckSummary:
    def test_counts_pages_flagged_by_each_check_even_when_the_correction_fixes_them(
        self, one_file_repo, monkeypatch, capsys
    ):
        llm = ScriptedLlm(_fixture_page(relationships="Calls `src/invented.ts`."), _fixture_page())
        summary = _run(one_file_repo, llm, monkeypatch)

        assert summary.counts.flagged[CheckKind.RELATIONSHIP] == 1
        assert summary.counts.flagged[CheckKind.SYMBOL] == 0
        assert "LLM Wiki : check relationship: flagged 1 of 1 pages" in capsys.readouterr().out

    def test_a_good_page_prints_no_check_lines(self, one_file_repo, monkeypatch, capsys):
        _run(one_file_repo, ScriptedLlm(_fixture_page()), monkeypatch)
        assert "check " not in capsys.readouterr().out

    def test_render_checks_lists_only_flagged_kinds_in_check_order(self):
        counts = llm_wiki.PageCounts(
            regenerated=400,
            flagged={CheckKind.EMPTY_SECTION: 2, CheckKind.STRUCTURE: 0, CheckKind.SYMBOL: 5},
        )
        assert counts.render_checks() == [
            "check symbol: flagged 5 of 400 pages",
            "check empty-section: flagged 2 of 400 pages",
        ]


class TestWeakModelWarning:
    def test_small_local_model_is_warned_before_any_page_call(self, one_file_repo, monkeypatch, capsys):
        monkeypatch.setattr(llm_wiki, "call_llm", ScriptedLlm(_fixture_page()))
        llm_wiki.generate(str(one_file_repo), LlmTarget("ollama", "qwen3:8b"))

        out = capsys.readouterr().out
        assert "qwen3:8b is a small model" in out and "14B+" in out

    def test_big_local_model_is_not_warned(self, one_file_repo, monkeypatch, capsys):
        monkeypatch.setattr(llm_wiki, "call_llm", ScriptedLlm(_fixture_page()))
        llm_wiki.generate(str(one_file_repo), LlmTarget("ollama", "qwen3:27b"))
        assert "small model" not in capsys.readouterr().out

    def test_no_warning_when_nothing_needs_the_llm(self, one_file_repo, monkeypatch, capsys):
        monkeypatch.setattr(llm_wiki, "call_llm", ScriptedLlm(_fixture_page()))
        small = LlmTarget("ollama", "qwen3:8b")
        llm_wiki.generate(str(one_file_repo), small)
        capsys.readouterr()

        llm_wiki.generate(str(one_file_repo), small)
        assert "small model" not in capsys.readouterr().out


class TestPathCheckInTheCorrectionLoop:
    def test_dead_path_gets_a_correction_round(self, one_file_repo, monkeypatch):
        dead = _page() + "\n## Notes\nSee `src/ghost.ts`.\n"
        dead = dead.replace("Calls `src/loader.ts`.", _STANDALONE)
        llm = ScriptedLlm(dead, _fixture_page())
        summary = _run(one_file_repo, llm, monkeypatch)

        assert _page_calls(llm) == 2
        assert summary.counts.flagged[CheckKind.PATH] == 1
        assert "`src/ghost.ts` is not a file in this repository" in llm.prompts[1]


class TestTruncationMarker:
    def test_a_long_file_ends_with_a_marker_that_says_what_it_is(self, tmp_path):
        source = tmp_path / "big.ts"
        source.write_text("x" * (llm_wiki._MAX_FILE_CHARS + 500))
        text = llm_wiki._read_truncated(source)

        total = llm_wiki._MAX_FILE_CHARS + 500
        assert text.endswith(f"[file continues: showing {llm_wiki._MAX_FILE_CHARS} of {total} chars]")
        assert "truncated" not in text

    def test_a_short_file_has_no_marker(self, tmp_path):
        source = tmp_path / "small.ts"
        source.write_text("const a = 1\n")
        assert llm_wiki._read_truncated(source) == "const a = 1\n"

    def test_the_page_prompt_forbids_mentioning_the_cut(self, one_file_repo, monkeypatch):
        llm = ScriptedLlm(_fixture_page())
        _run(one_file_repo, llm, monkeypatch)
        assert "[file continues:" in llm.prompts[0]
        assert "Never mention it" in llm.prompts[0]
