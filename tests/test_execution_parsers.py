"""Characterization tests for execution.py's line-based YAML readers and the Markdown renderer.

The readers are hand-rolled on purpose (no PyYAML in the host-side script), so
these pin what they do with the YAML shapes real repos use — including the ones
they deliberately do not understand.
"""

from __future__ import annotations

from pathlib import Path

from repo import execution

_WORKFLOW = """\
name: CI
on: push
jobs:
  test:
    steps:
      - name: Test
        run: pytest -q
      - name: Lint
        run: ruff check .
      - name: Build
        run: |
          make build
          make test

      - name: Fold
        run: >-
          echo folded
          line
      - name: Again
        run: pytest -q
"""


def _write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


class TestReadWorkflows:
    def test_no_directory_is_empty(self, tmp_path):
        assert execution._read_workflows(tmp_path / "missing") == []

    def test_name_and_run_commands(self, tmp_path):
        wf_dir = tmp_path / ".github" / "workflows"
        _write(wf_dir / "ci.yml", _WORKFLOW)

        [wf] = execution._read_workflows(wf_dir)

        assert wf["name"] == "CI"
        assert wf["file"] == ".github/workflows/ci.yml"
        assert wf["run_commands"] == [
            "pytest -q",
            "ruff check .",
            "make build\nmake test",
            "echo folded\nline",
        ], "inline runs, block scalars (| and >-) kept as multi-line, duplicates dropped"

    def test_quoted_name_is_unquoted(self, tmp_path):
        wf_dir = tmp_path / ".github" / "workflows"
        _write(wf_dir / "a.yaml", "name: 'Release build'\njobs: {}\n")

        assert execution._read_workflows(wf_dir)[0]["name"] == "Release build"

    def test_run_commands_are_capped(self, tmp_path):
        wf_dir = tmp_path / ".github" / "workflows"
        steps = "\n".join(f"      - name: s{i}\n        run: step-{i}" for i in range(execution._MAX_WORKFLOW_RUN_COMMANDS + 5))
        _write(wf_dir / "ci.yml", f"name: Big\njobs:\n  a:\n    steps:\n{steps}\n")

        assert len(execution._read_workflows(wf_dir)[0]["run_commands"]) == execution._MAX_WORKFLOW_RUN_COMMANDS

    def test_yml_files_sort_before_yaml_within_the_listing(self, tmp_path):
        wf_dir = tmp_path / ".github" / "workflows"
        _write(wf_dir / "b.yml", "name: B\n")
        _write(wf_dir / "a.yaml", "name: A\n")

        assert [w["name"] for w in execution._read_workflows(wf_dir)] == ["A", "B"]

    def test_dash_prefixed_run_key_is_not_recognised(self, tmp_path):
        """`- run: x` carries a list dash before the key, which the line pattern does not allow."""
        wf_dir = tmp_path / ".github" / "workflows"
        _write(wf_dir / "ci.yml", "name: D\njobs:\n  a:\n    steps:\n      - run: pytest\n")

        assert execution._read_workflows(wf_dir)[0]["run_commands"] == []

    def test_flow_style_run_is_read_as_a_plain_value(self, tmp_path):
        """No YAML parser: `{ run: x }` flow mappings are not recognised as a run key."""
        wf_dir = tmp_path / ".github" / "workflows"
        _write(wf_dir / "ci.yml", "name: F\njobs:\n  a:\n    steps: [{ run: pytest }]\n")

        assert execution._read_workflows(wf_dir)[0]["run_commands"] == []

    def test_anchors_are_not_expanded(self, tmp_path):
        """A step reusing an anchor has no `run:` line of its own, so it contributes nothing."""
        wf_dir = tmp_path / ".github" / "workflows"
        _write(wf_dir / "ci.yml", "name: A\nx: &s\n  run: build\njobs:\n  a:\n    steps:\n      - *s\n")

        assert execution._read_workflows(wf_dir)[0]["run_commands"] == ["build"]


class TestReadComposeServicesShapes:
    def test_four_space_indent(self, tmp_path):
        compose = _write(
            tmp_path / "docker-compose.yml",
            "services:\n    web:\n        image: nginx\n        volumes:\n            - ./a:/a\n"
            "    db:\n        build: .\n        depends_on:\n            - web\n",
        )

        web, db = execution._read_compose_services(compose)

        assert (web["name"], web["image"], web["volumes"]) == ("web", "nginx", ["./a:/a"])
        assert (db["build"], db["depends_on"]) == (True, ["web"])

    def test_flow_style_lists_are_ignored(self, tmp_path):
        compose = _write(
            tmp_path / "docker-compose.yml",
            "services:\n  web:\n    image: nginx\n    depends_on: [db]\n    volumes: ['./a:/a']\n",
        )

        [web] = execution._read_compose_services(compose)

        assert web["depends_on"] == [] and web["volumes"] == []

    def test_stops_at_the_next_top_level_key(self, tmp_path):
        compose = _write(
            tmp_path / "docker-compose.yml",
            "services:\n  web:\n    image: nginx\nvolumes:\n  data:\n",
        )

        assert [s["name"] for s in execution._read_compose_services(compose)] == ["web"]

    def test_comments_and_blank_lines_are_skipped(self, tmp_path):
        compose = _write(
            tmp_path / "docker-compose.yml",
            "# top\nservices:\n\n  # the web tier\n  web:\n    image: nginx\n",
        )

        assert execution._read_compose_services(compose)[0]["image"] == "nginx"

    def test_multiline_scalar_under_a_service_does_not_leak_into_lists(self, tmp_path):
        compose = _write(
            tmp_path / "docker-compose.yml",
            "services:\n  web:\n    image: nginx\n    command: >\n      - not a volume\n    volumes:\n      - ./x:/x\n",
        )

        assert execution._read_compose_services(compose)[0]["volumes"] == ["./x:/x"]

    def test_unknown_key_resets_the_list_being_collected(self, tmp_path):
        compose = _write(
            tmp_path / "docker-compose.yml",
            "services:\n  web:\n    volumes:\n      - ./a:/a\n    ports:\n      - 80:80\n",
        )

        assert execution._read_compose_services(compose)[0]["volumes"] == ["./a:/a"]


class TestReadPyprojectScripts:
    def test_collects_project_poetry_and_poe_sections(self, tmp_path):
        pyproject = _write(
            tmp_path / "pyproject.toml",
            '[project.scripts]\nrun = "pkg:main"\n'
            '[tool.poetry.scripts]\ncli = "pkg:cli"\nobj = { callable = "pkg:obj" }\n'
            '[tool.poe.tasks]\ntest = "pytest"\nall = ["lint", "test"]\ncheck = { cmd = "ruff check" }\n'
            'seq = { sequence = ["a", "b"] }\n',
        )

        assert execution._read_pyproject_scripts(pyproject) == {
            "run": "pkg:main",
            "cli": "pkg:cli",
            "obj": "callable:pkg:obj",
            "poe:test": "pytest",
            "poe:all": "lint && test",
            "poe:check": "ruff check",
            "poe:seq": "a && b",
        }

    def test_missing_or_invalid_file_is_empty(self, tmp_path):
        assert execution._read_pyproject_scripts(tmp_path / "nope.toml") == {}
        assert execution._read_pyproject_scripts(_write(tmp_path / "bad.toml", "[[[")) == {}


class TestQuickCommands:
    def test_canonical_names_make_the_cap_before_keyword_matches(self):
        scripts = {f"lint:{i}": "x" for i in range(30)} | {"test": "jest"}

        quick = execution._quick_commands(scripts, [], {})

        assert quick[0] == "npm run test"
        assert len(quick) == execution._MAX_QUICK_COMMANDS

    def test_poe_tasks_render_as_poe_commands(self):
        assert execution._quick_commands({}, [], {"poe:test": "pytest"}) == ["poe test"]


def _render(**overrides) -> str:
    facts = {
        "package_scripts": {},
        "make_targets": [],
        "pyproject_scripts": {},
        "workflows": [],
        "migration_paths": [],
        "migration_hints": [],
        "compose_files": [],
        "required_env": [],
        "env_var_count": 0,
    }
    return execution._render_markdown(execution.ExecutionFacts(**{**facts, **overrides}))


class TestRenderMarkdown:
    def test_empty_repo_still_has_every_fallback_line(self):
        md = _render()

        assert md.startswith("# Execution Knowledge\n")
        assert "- No obvious build/test/lint/dev commands detected." in md
        assert "- No script metadata detected." in md
        assert "- No GitHub Actions workflows detected." in md
        assert "- No migration directories or common migration tool files detected." in md
        assert "## Container Runtime" not in md
        assert "## Required Environment" not in md

    def test_compose_section(self):
        md = _render(compose_files=[{
            "file": "docker-compose.yml",
            "services": [{"name": "web", "image": "nginx", "build": False, "volumes": ["./a:/a"], "depends_on": ["db"]}],
        }])

        assert "### `docker-compose.yml`" in md
        assert "- **web** — image `nginx`" in md
        assert "  - depends on: db" in md
        assert "    - `./a:/a`" in md
        assert "Run pattern: `docker compose -f docker-compose.yml run --rm <service> <command>`" in md

    def test_required_env_beats_the_count_fallback(self):
        assert "- `A=1`" in _render(required_env=[("A", "1")], env_var_count=9)
        assert "- `B`" in _render(required_env=[("B", "")])
        assert "defines 9 variables" in _render(env_var_count=9)

    def test_script_sections_and_workflow_commands(self):
        md = _render(
            package_scripts={"test": "jest"},
            make_targets=["build"],
            pyproject_scripts={"run": "pkg:main"},
            workflows=[{"file": "ci.yml", "name": "CI", "run_commands": ["a\nb"]}],
            migration_paths=["db/migrate"],
            migration_hints=["alembic.ini"],
        )

        assert "### package.json\n- `test` → `jest`" in md
        assert "### Makefile\n- `build`" in md
        assert "### pyproject.toml\n- `run` → `pkg:main`" in md
        assert "- `ci.yml` — CI\n  - `run: a ⏎ b`" in md
        assert "### Migration directories\n- `db/migrate`" in md
        assert "### Tool hint files\n- `alembic.ini`" in md
