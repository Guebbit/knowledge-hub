"""Tests for repo.floorplan: the pin is checked before any third-party code runs."""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

import pytest

from repo import floorplan
from shared import config
from shared.utils import UserError


def _git_output(monkeypatch: pytest.MonkeyPatch, *, head: str, status: str) -> None:
    """Make `git rev-parse HEAD` and `git status --porcelain` answer `head` and `status`."""
    answers = {"rev-parse": head, "status": status}
    monkeypatch.setattr(floorplan.git, "output", lambda _p, args: answers[args[0]])


class TestPin:
    def test_pin_is_exactly_forty_lowercase_hex_characters(self):
        assert re.fullmatch(r"[0-9a-f]{40}", floorplan.FLOORPLAN_SHA)

    def test_each_pin_gets_its_own_checkout_folder(self):
        assert floorplan.checkout_dir(Path("/c")) == Path("/c") / floorplan.FLOORPLAN_SHA

    def test_cache_is_outside_the_repo(self):
        assert not Path(config.FLOORPLAN_CACHE_DIR).is_relative_to(Path("/target-repo"))


class TestCheckoutIsPinned:
    def test_dirty_checkout_is_not_reused(self, tmp_path, monkeypatch):
        (tmp_path / ".git").mkdir()
        _git_output(monkeypatch, head=floorplan.FLOORPLAN_SHA, status=" M file")
        assert floorplan._checkout_is_pinned(tmp_path) is False

    def test_checkout_at_another_commit_is_not_reused(self, tmp_path, monkeypatch):
        (tmp_path / ".git").mkdir()
        _git_output(monkeypatch, head="f" * 40, status="")
        assert floorplan._checkout_is_pinned(tmp_path) is False

    def test_clean_pinned_checkout_is_reused(self, tmp_path, monkeypatch):
        (tmp_path / ".git").mkdir()
        _git_output(monkeypatch, head=floorplan.FLOORPLAN_SHA, status="")
        assert floorplan._checkout_is_pinned(tmp_path) is True


class TestFetchPinned:
    def test_refuses_and_removes_a_checkout_at_another_commit(self, tmp_path, monkeypatch):
        """If git ends up somewhere other than the pin, nothing may run."""

        def fake_capture(_path, args):
            out = "f" * 40 if args[:1] == ["rev-parse"] else ""
            return subprocess.CompletedProcess(args, 0, stdout=out, stderr="")

        monkeypatch.setattr(floorplan.git, "capture", fake_capture)
        checkout = tmp_path / "fp"
        with pytest.raises(UserError, match="refusing to run"):
            floorplan._fetch_pinned(checkout)
        assert not checkout.exists()

    def test_git_failure_is_a_user_error(self, tmp_path, monkeypatch):
        monkeypatch.setattr(
            floorplan.git, "capture", lambda _p, args: subprocess.CompletedProcess(args, 1, stdout="", stderr="no network")
        )
        with pytest.raises(UserError, match="no network"):
            floorplan._fetch_pinned(tmp_path / "fp")


class TestPinnedScripts:
    def test_unverified_checkout_is_fetched_again(self, tmp_path, monkeypatch):
        fetched: list[Path] = []
        monkeypatch.setattr(floorplan, "_checkout_is_pinned", lambda _checkout: False)
        monkeypatch.setattr(floorplan, "_fetch_pinned", fetched.append)
        floorplan.pinned_scripts(tmp_path)
        assert fetched == [tmp_path / floorplan.FLOORPLAN_SHA]

    def test_verified_checkout_is_used_without_fetching(self, tmp_path, monkeypatch):
        fetched: list[Path] = []
        monkeypatch.setattr(floorplan, "_checkout_is_pinned", lambda _checkout: True)
        monkeypatch.setattr(floorplan, "_fetch_pinned", fetched.append)
        scripts = floorplan.pinned_scripts(tmp_path)
        assert fetched == []
        assert scripts == tmp_path / floorplan.FLOORPLAN_SHA / "skills/floorplan/scripts"


class TestRunScript:
    def _capture(self, monkeypatch: pytest.MonkeyPatch, result: subprocess.CompletedProcess) -> list[dict]:
        """Replace subprocess.run with one returning `result`; return the recorded calls."""
        calls: list[dict] = []

        def fake_run(command, **kwargs):
            calls.append({"command": command, **kwargs})
            return result

        monkeypatch.setattr(floorplan.subprocess, "run", fake_run)
        return calls

    def test_runs_the_script_on_the_repo_with_a_time_limit(self, monkeypatch):
        calls = self._capture(monkeypatch, subprocess.CompletedProcess([], 0, stdout="ok", stderr=""))
        out = floorplan.run_script(Path("/c/s"), "scan.mjs", repo=Path("/r"), args=["--out", "x"])
        assert out == "ok"
        assert calls[0]["command"] == ["node", "/c/s/scan.mjs", "/r", "--out", "x"]
        assert calls[0]["cwd"] == Path("/r")
        assert calls[0]["timeout"] > 0

    def test_failure_is_a_user_error_with_its_output(self, monkeypatch):
        self._capture(monkeypatch, subprocess.CompletedProcess([], 1, stdout="", stderr="boom"))
        with pytest.raises(UserError, match="scan.mjs failed:\nboom"):
            floorplan.run_script(Path("/c/s"), "scan.mjs", repo=Path("/r"), args=[])
