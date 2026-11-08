"""Tests for the safety rules around `2brain map`: what the run step can reach and what it cannot."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from repo import floorplan
from shared import config
from shared.utils import UserError

_ROOT = Path(__file__).resolve().parent.parent

# Node flags that widen what a confined process may do. None may ever appear.
# --allow-net exists on newer Node; the rest are the other permission grants.
_FORBIDDEN_NODE_FLAGS = ("--allow-net", "--allow-addons", "--allow-worker", "--allow-wasi", "--allow-fs-write=*")

_COMPOSE_FILES = ("docker-compose.yml", "docker-compose.windows.yml")

# Compose keys and mount fragments the bare map services must never carry:
# they would hand third-party code a secret or a writable path it does not need.
_FORBIDDEN_IN_MAP_SERVICES = ("env_file", "environment", "depends_on", "credentials", ".claude", "/vault", "/models")


def _service_block(compose_text: str, name: str) -> str:
    """The lines indented under `  <name>:` in a compose file, up to the next sibling key."""
    lines = compose_text.splitlines()
    start = lines.index(f"  {name}:")
    block: list[str] = []
    for line in lines[start + 1 :]:
        if line.strip() and not line.startswith("    "):
            break
        block.append(line)
    return "\n".join(block)


class TestPin:
    def test_pin_is_exactly_forty_lowercase_hex_characters(self):
        assert re.fullmatch(r"[0-9a-f]{40}", floorplan.FLOORPLAN_SHA)

    def test_each_pin_gets_its_own_checkout_folder(self):
        assert floorplan.checkout_dir(Path("/c")) == Path("/c") / floorplan.FLOORPLAN_SHA


class TestNodeCommand:
    def _command(self) -> list[str]:
        return floorplan._node_command(Path("/f/s.mjs"), Path("/r"), Path("/f"), Path("/r/.2brain/map"), ["x"])

    def test_always_runs_under_the_permission_model(self):
        assert self._command()[:2] == ["node", "--permission"]

    def test_never_grants_network_or_other_widening_flags(self):
        command = self._command()
        for flag in _FORBIDDEN_NODE_FLAGS:
            assert flag not in command

    def test_only_the_map_output_dir_is_writable(self):
        writes = [c for c in self._command() if c.startswith("--allow-fs-write")]
        assert writes == ["--allow-fs-write=/r/.2brain/map"]

    def test_checkout_is_readable_but_not_writable(self):
        command = self._command()
        assert "--allow-fs-read=/f" in command
        assert not any(c.startswith("--allow-fs-write") and c.endswith("/f") for c in command)


class TestCheckoutLocation:
    def test_cache_is_outside_the_repo_and_the_writable_map_dir(self):
        cache = Path(config.FLOORPLAN_CACHE_DIR)
        repo = Path("/target-repo")
        assert not cache.is_relative_to(repo)
        assert not cache.is_relative_to(repo / config.MAP_DIR)


class TestRunStepNeverFetches:
    def test_missing_checkout_is_an_error_naming_the_fix(self, tmp_path):
        with pytest.raises(UserError, match="run `2brain map`"):
            floorplan.pinned_scripts(tmp_path)

    def test_verified_checkout_gives_its_scripts_directory(self, tmp_path, monkeypatch):
        monkeypatch.setattr(floorplan, "_checkout_is_pinned", lambda _checkout: True)
        scripts = floorplan.pinned_scripts(tmp_path)
        assert scripts == tmp_path / floorplan.FLOORPLAN_SHA / "skills/floorplan/scripts"


class TestFetchStepRepairs:
    def test_unverified_checkout_is_fetched_again(self, tmp_path, monkeypatch):
        fetched: list[Path] = []
        monkeypatch.setattr(floorplan, "_checkout_is_pinned", lambda _checkout: False)
        monkeypatch.setattr(floorplan, "_fetch_pinned", fetched.append)
        assert floorplan.fetch_floorplan(tmp_path) == tmp_path / floorplan.FLOORPLAN_SHA
        assert fetched == [tmp_path / floorplan.FLOORPLAN_SHA]

    def test_verified_checkout_is_left_alone(self, tmp_path, monkeypatch):
        fetched: list[Path] = []
        monkeypatch.setattr(floorplan, "_checkout_is_pinned", lambda _checkout: True)
        monkeypatch.setattr(floorplan, "_fetch_pinned", fetched.append)
        floorplan.fetch_floorplan(tmp_path)
        assert fetched == []


@pytest.mark.parametrize("compose_file", _COMPOSE_FILES)
class TestComposeServices:
    def test_run_step_has_no_network(self, compose_file: str):
        block = _service_block((_ROOT / compose_file).read_text(encoding="utf-8"), "map-run")
        assert "network_mode: none" in block

    def test_fetch_step_keeps_the_network(self, compose_file: str):
        block = _service_block((_ROOT / compose_file).read_text(encoding="utf-8"), "map-fetch")
        assert "network_mode" not in block

    @pytest.mark.parametrize("service", ["map-fetch", "map-run"])
    def test_map_services_carry_no_secrets_or_extra_mounts(self, compose_file: str, service: str):
        block = _service_block((_ROOT / compose_file).read_text(encoding="utf-8"), service)
        for fragment in _FORBIDDEN_IN_MAP_SERVICES:
            assert fragment not in block
