"""
Execution-knowledge extractor for 2brain.

Builds a repo-local markdown summary of practical execution metadata:
- build/test/lint/dev scripts
- CI run commands
- migration locations and tool hints

Output:
- <repo>/<config.OUT_DIR>/EXECUTION.md
"""
from __future__ import annotations

import json
import os
import re
import tomllib
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

from repo import git
from shared import config

_SCRIPT_KEYWORDS = ("test", "build", "lint", "start", "dev", "check", "format")
# Priority order for _quick_commands' first pass: an exact-match canonical name
# always makes the cap, even when dozens of `lint:*`/`check:*` variants would
# otherwise crowd it out in file order.
_CANONICAL_QUICK_COMMANDS = ("test", "build", "dev", "start", "lint", "format", "check", "typecheck", "ts-check")
_MAX_WORKFLOW_RUN_COMMANDS = 12
_MAX_MIGRATION_PATHS = 20
_MAX_QUICK_COMMANDS = 20
_MAKEFILE_TARGET_PATTERN = re.compile(r"^([A-Za-z0-9_.-]+)\s*:(?![=])")
_WORKFLOW_NAME_PATTERN = re.compile(r"^\s*name:\s*(.+)\s*$")
_WORKFLOW_RUN_PATTERN = re.compile(r"^(\s*)run:\s*(.*)\s*$")
_YAML_BLOCK_SCALAR_PATTERN = re.compile(r"^[|>][0-9]?[-+]?$")
# Directory-path suffixes (posix, no leading slash) that count as a migration
# directory, matched against git-tracked paths only — see _tracked_directories.
_MIGRATION_DIR_SUFFIXES = (
    "alembic/versions",
    "prisma/migrations",
    "db/migrate",
    "migrations",
    "migration",
    "sql/migrations",
)
_MIGRATION_HINT_FILES = (
    "alembic.ini",
    "prisma/schema.prisma",
    "liquibase.properties",
    "flyway.conf",
    "manage.py",
)
# Modern and legacy compose naming, base file plus per-environment variants
# (docker-compose.production.yml, compose.test.yaml, ...).
_COMPOSE_GLOBS = ("compose.y*ml", "compose.*.y*ml", "docker-compose.y*ml", "docker-compose.*.y*ml")
_COMPOSE_BASE_NAMES = ("compose.yml", "compose.yaml", "docker-compose.yml", "docker-compose.yaml")
_COMPOSE_LIST_ITEM_PATTERN = re.compile(r"^\s*-\s*(.+?)\s*$")
_ENV_SECTION_HEADER_PATTERN = re.compile(r"^#\s*──+\s*([A-Z][A-Z0-9 /]*[A-Z0-9])\s*──+")
_ENV_VAR_PATTERN = re.compile(r"^([A-Z][A-Z0-9_]*)=(.*)$")


@dataclass(frozen=True)
class ExecutionFacts:
    """Everything extracted from a repo's metadata that EXECUTION.md reports."""

    package_scripts: dict[str, str]
    make_targets: list[str]
    pyproject_scripts: dict[str, str]
    workflows: list[dict[str, object]]
    migration_paths: list[str]
    migration_hints: list[str]
    compose_files: list[dict[str, object]]
    required_env: list[tuple[str, str]]
    env_var_count: int


def _read_facts(repo: Path) -> ExecutionFacts:
    """Read every metadata source the report draws on."""
    migration_paths, migration_hints = _read_migrations(repo)
    env_example = repo / ".env-example"
    return ExecutionFacts(
        package_scripts=_read_package_scripts(repo / "package.json"),
        make_targets=_read_make_targets(repo / "Makefile"),
        pyproject_scripts=_read_pyproject_scripts(repo / "pyproject.toml"),
        workflows=_read_workflows(repo / ".github" / "workflows"),
        migration_paths=migration_paths,
        migration_hints=migration_hints,
        compose_files=_read_compose_files(repo),
        required_env=_read_required_env(env_example),
        env_var_count=_read_env_var_count(env_example),
    )


def generate(repo_path: str) -> None:
    """Generate <OUT_DIR>/EXECUTION.md for the target repository."""
    repo = Path(repo_path)
    output = repo / config.OUT_DIR / "EXECUTION.md"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(_render_markdown(_read_facts(repo)))
    print(f"Execution: {output}")


def _read_package_scripts(path: Path) -> dict[str, str]:
    """Read package.json scripts as a string->string map."""
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}
    scripts = data.get("scripts")
    if not isinstance(scripts, dict):
        return {}
    return _string_dict(scripts)


def _read_make_targets(path: Path) -> list[str]:
    """Parse user-invokable Makefile targets, excluding internals/pattern rules."""
    if not path.exists():
        return []
    targets: list[str] = []
    seen: set[str] = set()
    with path.open(encoding="utf-8", errors="replace") as handle:
        for line in handle:
            if not line.strip() or line.startswith("\t") or line.lstrip().startswith("#"):
                continue
            match = _MAKEFILE_TARGET_PATTERN.match(line)
            if not match:
                continue
            target = match.group(1)
            if target.startswith(".") or "%" in target or target in seen:
                continue
            seen.add(target)
            targets.append(target)
    return targets


def _poetry_scripts(data: dict[str, object]) -> dict[str, str]:
    """[tool.poetry.scripts]: entry points as strings, or `{callable = ...}` tables."""
    raw = data.get("tool", {}).get("poetry", {}).get("scripts", {})
    if not isinstance(raw, dict):
        return {}
    scripts: dict[str, str] = {}
    for name, value in raw.items():
        if not isinstance(name, str):
            continue
        if isinstance(value, str):
            scripts[name] = value
        elif isinstance(value, dict) and isinstance(value.get("callable"), str):
            scripts[name] = f"callable:{value['callable']}"
    return scripts


def _poe_scripts(data: dict[str, object]) -> dict[str, str]:
    """[tool.poe.tasks], keyed `poe:<name>`, each flattened to one shell command."""
    raw = data.get("tool", {}).get("poe", {}).get("tasks", {})
    if not isinstance(raw, dict):
        return {}
    scripts: dict[str, str] = {}
    for name, value in raw.items():
        normalized = _normalize_poe_task(value) if isinstance(name, str) else None
        if normalized:
            scripts[f"poe:{name}"] = normalized
    return scripts


def _read_pyproject_scripts(path: Path) -> dict[str, str]:
    """Collect runnable script/task definitions from common pyproject sections."""
    if not path.exists():
        return {}
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError:
        return {}

    project_scripts = data.get("project", {}).get("scripts", {})
    scripts = _string_dict(project_scripts) if isinstance(project_scripts, dict) else {}
    scripts.update(_poetry_scripts(data))
    scripts.update(_poe_scripts(data))
    return scripts


def _normalize_poe_task(value: object) -> str | None:
    """Normalize Poe task definitions (string/list/dict) into one shell command."""
    if isinstance(value, str):
        return value
    if isinstance(value, list):
        parts = [item for item in value if isinstance(item, str)]
        return " && ".join(parts) if parts else None
    if isinstance(value, dict):
        cmd = value.get("cmd")
        if isinstance(cmd, str):
            return cmd
        sequence = value.get("sequence")
        if isinstance(sequence, list):
            parts = [item for item in sequence if isinstance(item, str)]
            return " && ".join(parts) if parts else None
    return None


def _string_dict(raw: dict[object, object]) -> dict[str, str]:
    """Filter a mixed dict to only string keys and string values."""
    return {k: v for k, v in raw.items() if isinstance(k, str) and isinstance(v, str)}


def _matches_script_keyword(name: str) -> bool:
    """Return True when a script name hints at build/test/lint/dev style usage."""
    tokens = [token for token in re.split(r"[^a-z0-9]+", name.lower()) if token]
    return any(token in _SCRIPT_KEYWORDS for token in tokens)


def _workflow_name(line: str) -> str | None:
    """The workflow's display name when `line` is a `name:` key, else None."""
    match = _WORKFLOW_NAME_PATTERN.match(line)
    return match.group(1).strip().strip("\"'") if match else None


def _read_block_scalar(lines: list[str], start: int, run_indent: int) -> tuple[str, int]:
    """Read a `|` / `>` block scalar that begins on line `start`.

    Returns (its text with blank lines dropped, index of the first line after the
    block). The block ends at the first non-blank line indented no deeper than
    the `run:` key that opened it.
    """
    block_lines: list[str] = []
    i = start
    while i < len(lines):
        line = lines[i]
        if line.strip():
            if len(line) - len(line.lstrip(" ")) <= run_indent:
                break
            block_lines.append(line.strip())
        i += 1
    return "\n".join(block_lines), i


def _read_run_command(lines: list[str], i: int, run_match: re.Match[str]) -> tuple[str | None, int]:
    """The command of the `run:` key at line `i`, and the index to resume scanning from."""
    run_value = run_match.group(2).strip()
    if _YAML_BLOCK_SCALAR_PATTERN.match(run_value):
        return _read_block_scalar(lines, i + 1, len(run_match.group(1)))
    return run_value or None, i + 1


def _scan_workflow(lines: list[str]) -> tuple[str | None, list[str]]:
    """(workflow name, distinct `run:` commands in file order) from one workflow's lines."""
    name: str | None = None
    run_commands: list[str] = []
    i = 0
    while i < len(lines):
        if name is None:
            name = _workflow_name(lines[i])
        run_match = _WORKFLOW_RUN_PATTERN.match(lines[i])
        if not run_match:
            i += 1
            continue
        cmd, i = _read_run_command(lines, i, run_match)
        if cmd and cmd not in run_commands:
            run_commands.append(cmd)
    return name, run_commands


def _read_workflows(dir_path: Path) -> list[dict[str, object]]:
    """Extract workflow names and run commands from GitHub Actions YAML files."""
    if not dir_path.exists():
        return []

    workflows: list[dict[str, object]] = []
    for wf in sorted(list(dir_path.glob("*.yml")) + list(dir_path.glob("*.yaml"))):
        name, run_commands = _scan_workflow(wf.read_text(encoding="utf-8", errors="replace").splitlines())
        workflows.append(
            {
                "file": str(wf.relative_to(dir_path.parent.parent)),
                "name": name,
                "run_commands": run_commands[:_MAX_WORKFLOW_RUN_COMMANDS],
            }
        )
    return workflows


def _tracked_directories(repo: Path) -> set[str]:
    """Every directory (and ancestor) containing a git-tracked file, posix-relative.

    `git ls-files` already respects .gitignore, so this skips node_modules/ and
    friends for free and is far cheaper than Path.glob('**/...') over them. Falls
    back to an os.walk that prunes the same common heavy/vcs dirs when the target
    isn't a git repository at all.
    """
    result = git.capture(str(repo), ["ls-files"])
    if result.returncode != 0:
        return _walked_directories(repo)

    dirs: set[str] = set()
    for line in result.stdout.splitlines():
        parent = PurePosixPath(line).parent
        while str(parent) != ".":
            dirs.add(str(parent))
            parent = parent.parent
    return dirs


def _walked_directories(repo: Path) -> set[str]:
    """Fallback directory scan for a non-git target, pruning node_modules/.git/dot-dirs."""
    dirs: set[str] = set()
    for dirpath, dirnames, _ in os.walk(repo):
        dirnames[:] = [d for d in dirnames if d != "node_modules" and not d.startswith(".")]
        rel = Path(dirpath).relative_to(repo)
        if str(rel) != ".":
            dirs.add(rel.as_posix())
    return dirs


def _is_migration_dir(rel_dir: str) -> bool:
    return any(rel_dir == suffix or rel_dir.endswith(f"/{suffix}") for suffix in _MIGRATION_DIR_SUFFIXES)


def _read_migrations(repo: Path) -> tuple[list[str], list[str]]:
    """Find likely migration directories (among git-tracked paths) and tool hint files."""
    migration_paths = sorted(d for d in _tracked_directories(repo) if _is_migration_dir(d))[:_MAX_MIGRATION_PATHS]
    hints = [rel for rel in _MIGRATION_HINT_FILES if (repo / rel).exists()]
    return migration_paths, hints


class _ComposeReader:
    """Line-by-line state machine over a compose file's `services:` block.

    Indent-agnostic: the unit is detected from the first service line under
    `services:` (service = 1 unit, its keys = 2 units, list items = 3+ units), so
    2-space and 4-space compose files parse identically. A full YAML parser
    (PyYAML) would be the only dependency of its kind in this stdlib-only script —
    revisit only if a real repo breaks this line parser.
    """

    def __init__(self) -> None:
        self.services: list[dict[str, object]] = []
        self._current: dict[str, object] | None = None
        self._current_key: str | None = None
        self._in_services = False
        self._unit = 0
        self._service_pattern: re.Pattern[str] | None = None

    def feed(self, line: str) -> bool:
        """Consume one line; False once the `services:` block has ended."""
        if not line.strip() or line.lstrip().startswith("#"):
            return True
        indent = len(line) - len(line.lstrip(" "))
        if line.rstrip() == "services:":
            self._in_services = True
            return True
        if not self._in_services:
            return True
        if indent == 0:
            # Back out to a top-level sibling key (volumes:, networks:, ...) — done.
            return False
        if self._service_pattern is None:
            self._unit = indent
            self._service_pattern = re.compile(rf"^ {{{indent}}}([A-Za-z0-9_.-]+):\s*$")
        self._consume(line, indent)
        return True

    def _consume(self, line: str, indent: int) -> None:
        """Route one in-block line: a new service, one of its keys, or a list item."""
        service_match = self._service_pattern.match(line) if indent == self._unit else None
        if service_match:
            self._current = {"name": service_match.group(1), "image": None, "build": False, "volumes": [], "depends_on": []}
            self.services.append(self._current)
            self._current_key = None
        elif self._current is None:
            return
        elif indent == self._unit * 2:
            self._current_key = self._read_service_key(line.strip())
        elif indent >= self._unit * 3 and self._current_key in ("volumes", "depends_on"):
            item_match = _COMPOSE_LIST_ITEM_PATTERN.match(line)
            if item_match:
                self._current[self._current_key].append(item_match.group(1))

    def _read_service_key(self, stripped: str) -> str | None:
        """Record image/build on the current service; return the list key to collect next, if any."""
        if stripped in ("volumes:", "depends_on:"):
            return stripped.removesuffix(":")
        if stripped.startswith("image:"):
            self._current["image"] = stripped.removeprefix("image:").strip()
        elif stripped.startswith("build:"):
            self._current["build"] = True
        return None


def _read_compose_services(path: Path) -> list[dict[str, object]]:
    """Extract service name, image/build, volumes, and depends_on from one compose file."""
    reader = _ComposeReader()
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if not reader.feed(line):
            break
    return reader.services


def _discover_compose_files(repo: Path) -> list[str]:
    """Find every compose file at the repo root: base file(s) first, then variants alphabetically."""
    found = {path.name for pattern in _COMPOSE_GLOBS for path in repo.glob(pattern) if path.is_file()}
    base = sorted(name for name in found if name in _COMPOSE_BASE_NAMES)
    variants = sorted(name for name in found if name not in _COMPOSE_BASE_NAMES)
    return base + variants


def _read_compose_files(repo: Path) -> list[dict[str, object]]:
    """Read every compose file present, so multi-environment setups are all documented."""
    return [{"file": name, "services": _read_compose_services(repo / name)} for name in _discover_compose_files(repo)]


def _read_required_env(path: Path) -> list[tuple[str, str]]:
    """Return (var, default-or-example) pairs from .env-example's REQUIRED section.

    Deliberately narrow: .env-example documents every optional preset/API key
    too, which would drown the one thing an assistant actually needs before it
    can run anything. The REQUIRED section header is the same convention the
    file already uses to mark them.
    """
    if not path.exists():
        return []
    in_required = False
    required: list[tuple[str, str]] = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        header_match = _ENV_SECTION_HEADER_PATTERN.match(line)
        if header_match:
            in_required = header_match.group(1).strip() == "REQUIRED"
            continue
        if not in_required:
            continue
        var_match = _ENV_VAR_PATTERN.match(line.strip())
        if var_match:
            required.append((var_match.group(1), var_match.group(2)))
    return required


def _read_env_var_count(path: Path) -> int:
    """Count every VAR=value assignment in .env-example, regardless of section.

    Backs the fallback pointer line for repos with no REQUIRED-section
    convention: a raw count is honest, guessing which vars are required is not.
    """
    if not path.exists():
        return 0
    return sum(1 for line in path.read_text(encoding="utf-8", errors="replace").splitlines() if _ENV_VAR_PATTERN.match(line.strip()))


def _pyproject_command(name: str) -> str:
    return f"poe {name.removeprefix('poe:')}" if name.startswith("poe:") else name


def _canonical_commands(
    name: str, package_scripts: dict[str, str], make_targets: list[str], pyproject_scripts: dict[str, str]
) -> list[str]:
    """Every way the canonical task `name` is invoked in this repo, across the three tools."""
    commands: list[str] = []
    if name in package_scripts:
        commands.append(f"npm run {name}")
    if name in make_targets:
        commands.append(f"make {name}")
    if name in pyproject_scripts:
        commands.append(_pyproject_command(name))
    elif f"poe:{name}" in pyproject_scripts:
        commands.append(_pyproject_command(f"poe:{name}"))
    return commands


def _keyword_commands(
    package_scripts: dict[str, str], make_targets: list[str], pyproject_scripts: dict[str, str]
) -> list[str]:
    """Commands whose names hint at build/test/lint/dev use, in file order per tool."""
    return [
        *(f"npm run {name}" for name in package_scripts if _matches_script_keyword(name)),
        *(f"make {target}" for target in make_targets if _matches_script_keyword(target)),
        *(_pyproject_command(name) for name in pyproject_scripts if _matches_script_keyword(name)),
    ]


def _quick_commands(
    package_scripts: dict[str, str],
    make_targets: list[str],
    pyproject_scripts: dict[str, str],
) -> list[str]:
    """Build a short, deduplicated list of likely day-to-day project commands.

    Two passes so `test` always makes the cap even when dozens of `lint:*`/
    `check:*` scripts sort ahead of it in file order: canonical names are
    collected first, in a fixed priority order, then everything else in file
    order until the same cap.
    """
    candidates = [
        cmd
        for name in _CANONICAL_QUICK_COMMANDS
        for cmd in _canonical_commands(name, package_scripts, make_targets, pyproject_scripts)
    ]
    candidates.extend(_keyword_commands(package_scripts, make_targets, pyproject_scripts))
    return list(dict.fromkeys(candidates))[:_MAX_QUICK_COMMANDS]


def _render_service(service: dict[str, object]) -> list[str]:
    """Markdown bullets for one compose service."""
    base = f"image `{service['image']}`" if service["image"] else "built from `build:`"
    lines = [f"- **{service['name']}** — {base}"]
    if service["depends_on"]:
        lines.append(f"  - depends on: {', '.join(service['depends_on'])}")
    if service["volumes"]:
        lines.append("  - mounts:")
        lines.extend(f"    - `{volume}`" for volume in service["volumes"])
    return lines


def _render_compose(compose_files: list[dict[str, object]]) -> list[str]:
    """The Container Runtime section; empty when the repo has no compose files."""
    if not compose_files:
        return []
    lines = ["## Container Runtime"]
    for entry in compose_files:
        file_name = str(entry["file"])
        lines.extend(["", f"### `{file_name}`"])
        for service in entry["services"]:
            lines.extend(_render_service(service))
        lines.extend(["", f"Run pattern: `docker compose -f {file_name} run --rm <service> <command>`"])
    lines.append("")
    return lines


def _render_env(required_env: list[tuple[str, str]], env_var_count: int) -> list[str]:
    """The Required Environment section: the REQUIRED vars, else a count pointer, else nothing."""
    if required_env:
        body = [f"- `{var}={default}`" if default else f"- `{var}`" for var, default in required_env]
    elif env_var_count:
        body = [f"- `.env-example` defines {env_var_count} variables — copy it to `.env`."]
    else:
        return []
    return ["## Required Environment (.env-example)", *body, ""]


def _render_quick(facts: ExecutionFacts) -> list[str]:
    """The Quick Commands section."""
    quick = _quick_commands(facts.package_scripts, facts.make_targets, facts.pyproject_scripts)
    body = [f"- `{cmd}`" for cmd in quick] or ["- No obvious build/test/lint/dev commands detected."]
    return ["## Quick Commands", *body, ""]


def _render_scripts(facts: ExecutionFacts) -> list[str]:
    """The Project Scripts section, one subsection per tool that defines any."""
    lines = ["## Project Scripts"]
    if facts.package_scripts:
        lines.append("### package.json")
        lines.extend(f"- `{name}` → `{command}`" for name, command in facts.package_scripts.items())
    if facts.make_targets:
        lines.append("### Makefile")
        lines.extend(f"- `{target}`" for target in facts.make_targets)
    if facts.pyproject_scripts:
        lines.append("### pyproject.toml")
        lines.extend(f"- `{name}` → `{command}`" for name, command in facts.pyproject_scripts.items())
    if not (facts.package_scripts or facts.make_targets or facts.pyproject_scripts):
        lines.append("- No script metadata detected.")
    lines.append("")
    return lines


def _render_workflow(workflow: dict[str, object]) -> list[str]:
    """Markdown bullets for one CI workflow and its run commands."""
    file_name = str(workflow.get("file") or "unknown-workflow")
    lines = [f"- `{file_name}` — {workflow.get('name') or file_name}"]
    lines.extend(f"  - `run: {cmd.replace(chr(10), ' ⏎ ')}`" for cmd in workflow.get("run_commands", []))
    return lines


def _render_workflows(workflows: list[dict[str, object]]) -> list[str]:
    """The CI Workflows section."""
    body = [line for wf in workflows for line in _render_workflow(wf)] or ["- No GitHub Actions workflows detected."]
    return ["## CI Workflows", *body, ""]


def _render_migrations(paths: list[str], hints: list[str]) -> list[str]:
    """The Migrations section."""
    lines = ["## Migrations"]
    if paths:
        lines.append("### Migration directories")
        lines.extend(f"- `{path}`" for path in paths)
    if hints:
        lines.append("### Tool hint files")
        lines.extend(f"- `{path}`" for path in hints)
    if not paths and not hints:
        lines.append("- No migration directories or common migration tool files detected.")
    lines.append("")
    return lines


def _render_markdown(facts: ExecutionFacts) -> str:
    """Render extracted execution metadata into EXECUTION.md markdown."""
    lines = [
        "# Execution Knowledge",
        "",
        "_Generated by 2brain from repository metadata (scripts, CI, migrations)._",
        "",
        *_render_compose(facts.compose_files),
        *_render_env(facts.required_env, facts.env_var_count),
        *_render_quick(facts),
        *_render_scripts(facts),
        *_render_workflows(facts.workflows),
        *_render_migrations(facts.migration_paths, facts.migration_hints),
    ]
    return "\n".join(lines)
