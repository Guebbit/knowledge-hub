"""The subcommand list lives in four places; the parser is the source of truth.

2brain.sh and 2brain.ps1 run before Python exists, so they cannot ask the parser —
they keep their own lists. This fails the moment one of them drifts.
"""

from __future__ import annotations

import importlib.util
import re
from pathlib import Path

import pytest

_SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"


@pytest.fixture(scope="module")
def cli():
    """repo.py loaded by path: it shares its name with the repo/ package."""
    spec = importlib.util.spec_from_file_location("repo_cli_under_test", _SCRIPTS / "repo.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_every_parser_command_has_a_handler(cli):
    _, commands = cli._build_parser()
    assert set(commands) == set(cli._HANDLERS)


def test_shell_wrapper_lists_the_parser_commands(cli):
    _, commands = cli._build_parser()
    listed = re.search(r'^COMMANDS="([^"]*)"', (_SCRIPTS / "2brain.sh").read_text(), re.MULTILINE)
    assert listed, "COMMANDS=... line not found in 2brain.sh"
    assert set(listed.group(1).split()) == set(commands)


def test_powershell_wrapper_lists_the_parser_commands(cli):
    _, commands = cli._build_parser()
    listed = re.search(r"\$commands\s*=\s*@\(([^)]*)\)", (_SCRIPTS / "2brain.ps1").read_text())
    assert listed, "$commands = @(...) not found in 2brain.ps1"
    assert set(re.findall(r"'([^']+)'", listed.group(1))) == set(commands)


@pytest.mark.parametrize(
    ("argv", "expected"),
    [
        (["."], ["all", "."]),
        ([], ["all"]),
        (["--force-all"], ["all", "--force-all"]),
        (["wiki", "."], ["wiki", "."]),
        (["--help"], ["--help"]),
    ],
)
def test_default_command_is_all(cli, argv, expected):
    _, commands = cli._build_parser()
    assert cli._with_default_command(argv, commands) == expected


def test_no_map_belongs_to_all(cli):
    parser, _ = cli._build_parser()
    assert parser.parse_args(["all", ".", "--no-map"]).no_map is True


def test_no_map_is_rejected_on_another_command(cli):
    parser, _ = cli._build_parser()
    with pytest.raises(SystemExit):
        parser.parse_args(["graph", ".", "--no-map"])
