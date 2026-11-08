"""Characterization tests for llm_wiki.generate and modules.generate.

These pin what the two generators write, skip and prune when the LLM is stubbed,
so their internals can be restructured (and the provider/model threaded through
explicitly) without changing behaviour. The stub answers with a fixed body and
records every prompt it sees.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from repo import llm_wiki, modules
from repo.signature import Declaration
from shared import config
from shared.providers import LlmTarget

_TARGET = LlmTarget("test", "model-a")


_PAGE_FOR = re.compile(r"wiki page for the file `([^`]+)`")

_VALID_PAGE = (
    "# {path}\n\n## Purpose\nDoes one small thing for the tests.\n\n"
    "## Key elements\n- nothing named here\n\n## Relationships\nStands alone in the fixture.\n"
)


class FakeLlm:
    """Stands in for call_llm in a generator module; records prompts.

    Page prompts get a page that passes validation unless `reply` is given, so
    tests that are not about validation never trigger a correction round.
    """

    def __init__(self, reply: str | None = None) -> None:
        self.reply = reply
        self.prompts: list[str] = []

    def __call__(self, prompt: str, target: LlmTarget):
        self.prompts.append(prompt)
        if self.reply is not None:
            return self.reply, target
        page = _PAGE_FOR.search(prompt)
        return (_VALID_PAGE.format(path=page.group(1)) if page else "A body.\n"), target


def _make_repo(root: Path) -> None:
    """Three source files, a.ts <-> b.ts linked, c.ts alone, plus graph.json."""
    for name in ("a.ts", "b.ts", "c.ts"):
        (root / name).write_text(f"export const {name[0]} = 1\n")
    graph = root / config.GRAPH_JSON
    graph.parent.mkdir(parents=True, exist_ok=True)
    graph.write_text(json.dumps({
        "nodes": [{"id": n[0], "source_file": n} for n in ("a.ts", "b.ts", "c.ts")],
        "edges": [{"source": "a", "target": "b"}],
    }))


@pytest.fixture
def wiki_repo(tmp_path):
    _make_repo(tmp_path)
    return tmp_path


def _generate(repo: Path, fake: FakeLlm, monkeypatch, **kwargs):
    monkeypatch.setattr(llm_wiki, "call_llm", fake)
    return llm_wiki.generate(str(repo), _TARGET, **kwargs)


_FUNC_SRC = "export function go(a: number) {\n  return a\n}\n"


def _trust_declarations(monkeypatch, by_file) -> None:
    """Pretend the graph is current and clean, as it is right after `2brain graph`."""
    monkeypatch.setattr(llm_wiki, "trusted_declarations", lambda _repo: by_file)


class TestSignatureSkipsBodyEdits:
    """Editing only a function body must cost zero LLM calls; changing a
    definition must cost exactly one, for that file."""

    @pytest.fixture
    def trusted_repo(self, wiki_repo, monkeypatch):
        (wiki_repo / "a.ts").write_text(_FUNC_SRC)
        _trust_declarations(monkeypatch, {"a.ts": [Declaration("go()", 1)]})
        _generate(wiki_repo, FakeLlm(), monkeypatch, changed_files=None)
        return wiki_repo

    def test_body_only_edit_makes_no_llm_call(self, trusted_repo, monkeypatch):
        (trusted_repo / "a.ts").write_text(_FUNC_SRC.replace("return a", "return a + 1"))
        fake = FakeLlm()
        summary = _generate(trusted_repo, fake, monkeypatch, changed_files={"a.ts"})

        assert fake.prompts == []
        assert summary.counts.body_only == 1

    def test_body_only_edit_bumps_the_stored_hash(self, trusted_repo, monkeypatch):
        (trusted_repo / "a.ts").write_text(_FUNC_SRC.replace("return a", "return a + 1"))
        _generate(trusted_repo, FakeLlm(), monkeypatch, changed_files={"a.ts"})
        fake = FakeLlm()
        summary = _generate(trusted_repo, fake, monkeypatch, changed_files={"a.ts"})

        assert fake.prompts == []
        assert summary.counts.fresh >= 1 and summary.counts.body_only == 0

    def test_signature_edit_regenerates_exactly_that_file(self, trusted_repo, monkeypatch):
        (trusted_repo / "a.ts").write_text(_FUNC_SRC.replace("a: number", "a: string"))
        fake = FakeLlm()
        summary = _generate(trusted_repo, fake, monkeypatch, changed_files={"a.ts"})

        assert summary.written == ["a.ts.md"]
        assert len(fake.prompts) == 2  # the page + the overview

    def test_untrusted_graph_falls_back_to_content_hash(self, trusted_repo, monkeypatch):
        _trust_declarations(monkeypatch, {})
        (trusted_repo / "a.ts").write_text(_FUNC_SRC.replace("return a", "return a + 1"))
        summary = _generate(trusted_repo, FakeLlm(), monkeypatch, changed_files={"a.ts"})

        assert summary.written == ["a.ts.md"]
        assert summary.counts.body_only == 0

    def test_summary_line_is_printed(self, trusted_repo, monkeypatch, capsys):
        _generate(trusted_repo, FakeLlm(), monkeypatch, changed_files=None)
        assert "3 fresh, 0 body-only (skipped), 0 renamed, 0 regenerated" in capsys.readouterr().out


class TestRenameCarriesThePage:
    def _rename(self, repo: Path) -> None:
        (repo / "c.ts").rename(repo / "d.ts")
        graph = repo / config.GRAPH_JSON
        graph.write_text(json.dumps({
            "nodes": [{"id": n[0], "source_file": n} for n in ("a.ts", "b.ts", "d.ts")],
            "edges": [{"source": "a", "target": "b"}],
        }))

    def test_moved_file_keeps_its_page_without_an_llm_call(self, wiki_repo, monkeypatch):
        _generate(wiki_repo, FakeLlm(), monkeypatch, changed_files=None)
        self._rename(wiki_repo)
        fake = FakeLlm()
        summary = _generate(wiki_repo, fake, monkeypatch, changed_files=None)

        out = wiki_repo / config.LLM_WIKI_DIR
        assert summary.counts.renamed == 1
        assert len(fake.prompts) == 1  # the overview only; no page call
        assert (out / "d.ts.md").is_file() and not (out / "c.ts.md").exists()
        assert llm_wiki.page_frontmatter(out / "d.ts.md")["source"] == "d.ts"

    def test_copy_of_a_file_is_not_a_rename(self, wiki_repo, monkeypatch):
        _generate(wiki_repo, FakeLlm(), monkeypatch, changed_files=None)
        (wiki_repo / "d.ts").write_text((wiki_repo / "c.ts").read_text())
        graph = wiki_repo / config.GRAPH_JSON
        graph.write_text(json.dumps({
            "nodes": [{"id": n[0], "source_file": n} for n in ("a.ts", "b.ts", "c.ts", "d.ts")],
            "edges": [{"source": "a", "target": "b"}],
        }))
        summary = _generate(wiki_repo, FakeLlm(), monkeypatch, changed_files=None)

        assert summary.counts.renamed == 0
        assert (wiki_repo / config.LLM_WIKI_DIR / "c.ts.md").is_file()
        assert summary.written == ["d.ts.md"]


class TestLlmWikiGenerate:
    def test_missing_graph_raises(self, tmp_path, monkeypatch):
        with pytest.raises(FileNotFoundError):
            _generate(tmp_path, FakeLlm(), monkeypatch, changed_files=None)

    def test_full_run_writes_a_page_per_file_and_an_overview(self, wiki_repo, monkeypatch):
        fake = FakeLlm()
        summary = _generate(wiki_repo, fake, monkeypatch, changed_files=None)

        out = wiki_repo / config.LLM_WIKI_DIR
        assert sorted(summary.written) == ["a.ts.md", "b.ts.md", "c.ts.md"]
        assert (out / "OVERVIEW.md").is_file()
        assert len(fake.prompts) == 4  # three pages + the overview
        assert summary.page_count == 3
        assert summary.candidates == ["a.ts", "b.ts", "c.ts"]

    def test_page_records_source_hash_and_model(self, wiki_repo, monkeypatch):
        _generate(wiki_repo, FakeLlm(), monkeypatch, changed_files=None)

        fields = llm_wiki.page_frontmatter(wiki_repo / config.LLM_WIKI_DIR / "a.ts.md")
        assert fields["source"] == "a.ts"
        assert len(fields["sha256"]) == 64
        assert fields["model"] == "test:model-a"

    def test_second_run_regenerates_nothing(self, wiki_repo, monkeypatch):
        _generate(wiki_repo, FakeLlm(), monkeypatch, changed_files=None)
        fake = FakeLlm()
        summary = _generate(wiki_repo, fake, monkeypatch, changed_files=None)

        assert summary.written == []
        assert fake.prompts == []

    def test_changed_file_pulls_in_its_graph_neighbor_only(self, wiki_repo, monkeypatch):
        _generate(wiki_repo, FakeLlm(), monkeypatch, changed_files=None)
        (wiki_repo / "a.ts").write_text("export const a = 2\n")

        summary = _generate(wiki_repo, FakeLlm(), monkeypatch, changed_files={"a.ts"})

        # b.ts is a neighbor but its hash is unchanged, so only a.ts is rewritten.
        assert summary.written == ["a.ts.md"]

    def test_force_all_ignores_freshness(self, wiki_repo, monkeypatch):
        _generate(wiki_repo, FakeLlm(), monkeypatch, changed_files=None)
        summary = _generate(wiki_repo, FakeLlm(), monkeypatch, changed_files=None, force_all=True)

        assert len(summary.written) == 3

    def test_deleted_source_prunes_its_page(self, wiki_repo, monkeypatch):
        _generate(wiki_repo, FakeLlm(), monkeypatch, changed_files=None)
        (wiki_repo / "c.ts").unlink()
        graph = wiki_repo / config.GRAPH_JSON
        graph.write_text(json.dumps({
            "nodes": [{"id": n[0], "source_file": n} for n in ("a.ts", "b.ts")],
            "edges": [{"source": "a", "target": "b"}],
        }))

        summary = _generate(wiki_repo, FakeLlm(), monkeypatch, changed_files=set())

        assert summary.removed == ["c.ts.md"]
        assert not (wiki_repo / config.LLM_WIKI_DIR / "c.ts.md").exists()

    def test_dry_run_calls_no_llm_and_writes_nothing(self, wiki_repo, monkeypatch):
        fake = FakeLlm()
        summary = _generate(wiki_repo, fake, monkeypatch, changed_files=None, dry_run=True)

        assert fake.prompts == []
        assert summary.dry_run is True
        assert sorted(summary.planned) == ["a.ts", "b.ts", "c.ts"]
        assert not (wiki_repo / config.LLM_WIKI_DIR).exists()

    def test_page_is_on_disk_before_the_next_llm_call(self, wiki_repo, monkeypatch):
        """Crash safety: a run killed mid-way keeps every page already paid for."""
        out = wiki_repo / config.LLM_WIKI_DIR

        class DiesOnThird(FakeLlm):
            def __call__(self, prompt, target):
                if len(self.prompts) == 2:
                    raise RuntimeError("boom")
                return super().__call__(prompt, target)

        with pytest.raises(RuntimeError):
            _generate(wiki_repo, DiesOnThird(), monkeypatch, changed_files=None)

        assert len(list(out.rglob("*.ts.md"))) == 2


_GROUPED = {"src": ["src/a.ts", "src/b.ts"], "lib": ["lib/c.ts"]}
_PAGES = {"src/a.ts": "Does A.", "src/b.ts": "Does B.", "lib/c.ts": "Does C."}


def _gen_modules(repo: Path, fake: FakeLlm, monkeypatch, **kwargs):
    monkeypatch.setattr(modules, "call_llm", fake)
    return modules.generate(
        str(repo), _TARGET, grouped=_GROUPED, adjacency={"src/a.ts": {"lib/c.ts"}}, page_texts=_PAGES, **kwargs
    )


class TestModulesGenerate:
    def test_empty_grouping_raises(self, tmp_path, monkeypatch):
        monkeypatch.setattr(modules, "call_llm", FakeLlm())
        with pytest.raises(ValueError):
            modules.generate(str(tmp_path), _TARGET, grouped={}, adjacency={}, page_texts={})

    def test_writes_one_note_per_module_plus_the_index(self, tmp_path, monkeypatch):
        fake = FakeLlm()
        summary = _gen_modules(tmp_path, fake, monkeypatch)

        out = tmp_path / config.MODULES_DIR
        assert len(summary.written) == 3  # two modules + the index
        assert summary.module_count == 2
        assert len(fake.prompts) == 3
        assert len(list(out.glob("*.md"))) == 3
        assert (out / modules._CACHE_FILENAME).is_file()

    def test_second_run_is_a_no_op_for_llm(self, tmp_path, monkeypatch):
        _gen_modules(tmp_path, FakeLlm(), monkeypatch)
        fake = FakeLlm()
        summary = _gen_modules(tmp_path, fake, monkeypatch)

        assert fake.prompts == []
        assert summary.written == []

    def test_changed_member_text_regenerates_only_its_module(self, tmp_path, monkeypatch):
        _gen_modules(tmp_path, FakeLlm(), monkeypatch)
        pages = dict(_PAGES, **{"lib/c.ts": "Does C differently."})
        monkeypatch.setattr(modules, "call_llm", fake := FakeLlm())

        summary = modules.generate(
            str(tmp_path), _TARGET, grouped=_GROUPED, adjacency={"src/a.ts": {"lib/c.ts"}}, page_texts=pages
        )

        assert len(fake.prompts) == 1
        assert len(summary.written) == 1

    def test_dropped_module_is_pruned_with_its_cache_entry(self, tmp_path, monkeypatch):
        _gen_modules(tmp_path, FakeLlm(), monkeypatch)
        monkeypatch.setattr(modules, "call_llm", FakeLlm())

        summary = modules.generate(
            str(tmp_path), _TARGET, grouped={"src": _GROUPED["src"]}, adjacency={}, page_texts=_PAGES
        )

        assert len(summary.removed) == 1
        cache = json.loads((tmp_path / config.MODULES_DIR / modules._CACHE_FILENAME).read_text())
        assert set(cache["modules"]) == {"src", "__index__"}

    def test_dry_run_reports_plan_and_writes_nothing(self, tmp_path, monkeypatch):
        fake = FakeLlm()
        summary = _gen_modules(tmp_path, fake, monkeypatch, dry_run=True)

        assert fake.prompts == []
        assert summary.dry_run is True
        assert sorted(summary.planned) == ["lib", "src"]
        assert not (tmp_path / config.MODULES_DIR).exists()

    def test_cache_is_saved_after_each_body(self, tmp_path, monkeypatch):
        """Crash safety: a run that dies at module N keeps the N-1 bodies it paid for."""

        class DiesOnSecond(FakeLlm):
            def __call__(self, prompt, target):
                if len(self.prompts) == 1:
                    raise RuntimeError("boom")
                return super().__call__(prompt, target)

        with pytest.raises(RuntimeError):
            _gen_modules(tmp_path, DiesOnSecond(), monkeypatch)

        cache = json.loads((tmp_path / config.MODULES_DIR / modules._CACHE_FILENAME).read_text())
        assert len(cache["modules"]) == 1


class TestFallbackReachesLaterCalls:
    """call_llm returns the target it actually used; the generators must pass it on."""

    def test_wiki_pages_after_a_fallback_are_stamped_with_the_fallback(self, wiki_repo, monkeypatch):
        fallback = LlmTarget("ollama", "local")
        seen: list[LlmTarget] = []

        def llm(prompt, target):
            seen.append(target)
            return "body\n", (fallback if len(seen) >= 2 else target)

        monkeypatch.setattr(llm_wiki, "call_llm", llm)
        llm_wiki.generate(str(wiki_repo), _TARGET, changed_files=None)

        assert seen[0] == _TARGET
        assert all(t == fallback for t in seen[2:]), "calls after the fallback must use it"
        assert llm_wiki.page_frontmatter(wiki_repo / config.LLM_WIKI_DIR / "c.ts.md")["model"] == "ollama:local"
