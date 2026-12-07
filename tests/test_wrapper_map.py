"""The 2brain wrappers run every command, the map included, in the one scripts container.

2brain.sh is run for real against a fake container engine that logs every call.
2brain.ps1 cannot run here, so its text is checked for the same rules.
"""

from __future__ import annotations

import os
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

import pytest

_SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"

# Name of the repo folder the tests run against.
_REPO_NAME = "my-real-repo"

# The fake engine: logs its argv on one line and succeeds.
_FAKE_ENGINE = """#!/usr/bin/env bash
printf '%s\\n' "$*" >> "$FAKE_LOG"
printf '%s\\n' "PRESET_X=${PRESET_X-<unset>}" >> "$FAKE_LOG.env"
exit 0
"""

pytestmark = pytest.mark.skipif(shutil.which("bash") is None, reason="needs bash")


@dataclass(frozen=True)
class Run:
    """What one wrapper invocation did: its exit code, each engine call, and the paths it used."""

    code: int
    calls: list[list[str]]
    repo: Path
    cache: Path
    # What the engine saw for PRESET_X in its environment, one entry per call.
    preset_x: list[str]

    @property
    def only_call(self) -> list[str]:
        """The single engine call; fails the test when there was not exactly one."""
        assert len(self.calls) == 1, self.calls
        return self.calls[0]

    @property
    def mounts(self) -> list[str]:
        """The `-v` values of the single engine call."""
        call = self.only_call
        return [call[i + 1] for i, token in enumerate(call) if token == "-v"]


@pytest.fixture
def wrapper(tmp_path: Path):
    """A callable running a copy of 2brain.sh in a sandbox with a fake engine."""
    scripts = tmp_path / "scripts"
    scripts.mkdir()
    shutil.copy(_SCRIPTS / "2brain.sh", scripts / "2brain.sh")
    (tmp_path / "docker-compose.yml").write_text("services: {}\n")
    engine = tmp_path / "fake-engine"
    engine.write_text(_FAKE_ENGINE)
    engine.chmod(0o755)
    repo = tmp_path / _REPO_NAME
    repo.mkdir()
    log = tmp_path / "calls.log"

    def run(*args: str, extra_env: dict[str, str] | None = None) -> Run:
        log.write_text("")
        env = {
            **os.environ,
            **(extra_env or {}),
            "CONTAINER_ENGINE": str(engine),
            "FAKE_LOG": str(log),
            "XDG_CACHE_HOME": str(tmp_path / "cache"),
            "HOME": str(tmp_path),
        }
        env.pop("REPO_MODE", None)
        done = subprocess.run(
            ["bash", str(scripts / "2brain.sh"), *args],
            capture_output=True,
            text=True,
            env=env,
            cwd=tmp_path,
            timeout=60,
        )
        calls = [line.split() for line in log.read_text().splitlines()]
        env_log = log.with_name("calls.log.env")
        seen = env_log.read_text().splitlines() if env_log.exists() else []
        env_log.unlink(missing_ok=True)
        return Run(done.returncode, calls, repo, tmp_path / "cache" / "2brain" / "floorplan", seen)

    run.root = tmp_path
    return run


class TestOneContainer:
    @pytest.mark.parametrize("command", ["all", "map", "graph"])
    def test_each_command_is_one_scripts_container_call(self, wrapper, command):
        result = wrapper(command, _REPO_NAME)
        assert result.code == 0
        assert "scripts" in result.only_call
        assert result.only_call[-3:] == ["/scripts/repo.py", command, "/target-repo"]

    def test_no_map_is_passed_through_to_repo_py(self, wrapper):
        assert wrapper("all", _REPO_NAME, "--no-map").only_call[-1] == "--no-map"


class TestNoTerminal:
    """The tests run with no terminal on stdin, as in CI or a pipe."""

    @pytest.mark.parametrize("args", [("all", _REPO_NAME), ("-q", "a topic")])
    def test_compose_run_gets_dash_t(self, wrapper, args):
        call = wrapper(*args).only_call
        assert "-T" in call[: call.index("scripts")]


class TestEnvPrecedence:
    """The caller's environment wins; .env only fills what is unset."""

    def test_env_file_fills_an_unset_variable(self, wrapper):
        (wrapper.root / ".env").write_text("PRESET_X=from-env-file\n")
        assert wrapper("all", _REPO_NAME).preset_x == ["PRESET_X=from-env-file"]

    def test_caller_value_beats_the_env_file(self, wrapper):
        (wrapper.root / ".env").write_text("PRESET_X=from-env-file\n")
        result = wrapper("all", _REPO_NAME, extra_env={"PRESET_X": "from-caller"})
        assert result.preset_x == ["PRESET_X=from-caller"]

    def test_caller_empty_value_still_wins(self, wrapper):
        (wrapper.root / ".env").write_text("PRESET_X=from-env-file\n")
        assert wrapper("all", _REPO_NAME, extra_env={"PRESET_X": ""}).preset_x == ["PRESET_X="]

    def test_quotes_and_comments_in_the_env_file_still_parse(self, wrapper):
        (wrapper.root / ".env").write_text('# a comment\nPRESET_X="two words"  # trailing\n')
        assert wrapper("all", _REPO_NAME).preset_x == ["PRESET_X=two words"]


class TestMounts:
    def test_repo_is_mounted_writable_at_the_fixed_path(self, wrapper):
        result = wrapper("map", _REPO_NAME)
        assert f"{result.repo}:/target-repo:rw" in result.mounts

    def test_third_party_cache_is_created_and_mounted(self, wrapper):
        result = wrapper("map", _REPO_NAME)
        assert result.cache.is_dir()
        assert f"{result.cache}:/floorplan:rw" in result.mounts

    def test_host_repo_path_is_passed_for_the_printed_url(self, wrapper):
        result = wrapper("all", _REPO_NAME)
        assert f"REPO_HOST_PATH={result.repo}" in result.only_call

    def test_no_mount_path_is_built_from_the_repo_name(self, wrapper):
        result = wrapper("all", _REPO_NAME)
        assert f"/work/{_REPO_NAME}" not in " ".join(result.only_call)


class TestPowerShellWrapper:
    """2brain.ps1 cannot run here; these keep its text in step with 2brain.sh."""

    @pytest.fixture
    def text(self) -> str:
        return (_SCRIPTS / "2brain.ps1").read_text(encoding="utf-8")

    def test_mounts_the_repo_and_the_cache(self, text):
        assert '-v "${repoPath}:/target-repo:rw"' in text
        assert '-v "${cache}:/floorplan:rw"' in text

    def test_passes_the_host_repo_path(self, text):
        assert '-e "REPO_HOST_PATH=${repoPath}"' in text

    def test_compose_run_drops_the_pty_when_stdin_is_redirected(self, text):
        assert "[Console]::IsInputRedirected" in text
        assert text.count("@ttyFlags") == 2

    def test_has_no_separate_map_containers(self, text):
        assert "map-fetch" not in text
        assert "map-run" not in text
