"""Apply 2brain's build-time patches to the vendored CodeBoarding package.

Run by Dockerfile.scripts with CodeBoarding's own interpreter right after the
package is installed:

    /opt/codeboarding/bin/python /opt/codeboarding-patches/apply.py

Every patch is an exact-text replacement that must match *exactly once*. If a
future CodeBoarding release moves or rewrites an anchor, the build fails loudly
here instead of silently shipping the stock behaviour — the same guarantee the
old `sed ... && grep -q` chain gave, in one readable place. Re-running on an
already patched tree is a no-op.

Patches (anchors verified against CodeBoarding 0.13.8 and 0.13.10):

1. agents/agent.py — agent-invocation timeout from env.
   CodeBoarding hardcodes 300s for the first attempt and 600s on retry with no
   override. A slow local model can legitimately need longer, and since every
   retry restarts the same multi-turn reasoning chain from scratch, a too-short
   timeout just burns minutes on doomed retries. Read
   CODEBOARDING_AGENT_TIMEOUT_FIRST / _RETRY instead (repo/arch.py sets them from
   REPO_ARCH_AGENT_TIMEOUT), defaulting to the stock values.

2. agents/agent.py — context-window budget middleware.
   Wire ContextBudgetMiddleware (context_budget.py, installed alongside as
   `codeboarding_context_budget`) into create_agent() so tool results can never
   push the conversation past the model's real context window. See that module
   for the full rationale. No-op unless CODEBOARDING_CONTEXT_WINDOW is set.

3. agents/tools/read_file.py — read chunk size from env.
   readFile returns 300 lines per call; on a 32k window a handful of reads fill
   the whole conversation. Make the chunk CODEBOARDING_READ_FILE_LINES (default
   300, so stock behaviour is unchanged); repo/arch.py derives it from the
   window so a small local model reads in smaller pieces and can afford more of
   them before the budget guard has to step in.

4. diagram_analysis/diagram_generator.py — unique component names at save time.
   Names come from the LLM and CodeBoarding uses them as unique keys (page
   filenames, Mermaid ids, relation lookup), so one repeated name crashes
   render_docs(). Call unique_names.enforce_unique_names() in finalize_for_save so
   analysis.json itself is consistent. See unique_names.py for the rationale.

5. agents/validation.py + agents/details_agent.py — ask the model first.
   A validator rejects a child that reuses its parent's name (or a sibling's), so
   the repair loop gets the model to choose a real name; patch 4 stays as the
   guarantee when its attempts run out.
"""

from __future__ import annotations

import importlib
import py_compile
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
MIDDLEWARE_SOURCE = HERE / "context_budget.py"
MIDDLEWARE_MODULE = "codeboarding_context_budget"
UNIQUE_NAMES_SOURCE = HERE / "unique_names.py"
UNIQUE_NAMES_MODULE = "codeboarding_unique_names"


def _site_packages() -> Path:
    """Locate CodeBoarding's site-packages via the interpreter running this script."""
    agents = importlib.import_module("agents")
    return Path(agents.__file__).resolve().parent.parent


def _patch(path: Path, marker: str, replacements: list[tuple[str, str]]) -> None:
    text = path.read_text(encoding="utf-8")
    if marker in text:
        print(f"already patched: {path}")
        return
    for old, new in replacements:
        count = text.count(old)
        if count != 1:
            sys.exit(
                f"PATCH FAILED: anchor found {count} time(s) instead of once in {path}.\n"
                f"CodeBoarding changed; update patches/codeboarding/apply.py.\n--- anchor ---\n{old}"
            )
        text = text.replace(old, new)
    if marker not in text:
        sys.exit(f"PATCH FAILED: marker {marker!r} missing after patching {path}")
    path.write_text(text, encoding="utf-8")
    py_compile.compile(str(path), doraise=True)
    print(f"patched: {path}")


def patch_agent(site: Path) -> None:
    path = site / "agents" / "agent.py"
    text = path.read_text(encoding="utf-8")
    replacements: list[tuple[str, str]] = []
    if "\nimport os\n" not in text:
        replacements.append(("import json\n", "import json\nimport os\n"))
    replacements += [
        # (1) timeout from env
        (
            "            timeout_seconds = 300 if attempt == 0 else 600\n",
            "            timeout_seconds = (\n"
            "                int(os.environ.get(\"CODEBOARDING_AGENT_TIMEOUT_FIRST\", \"300\"))\n"
            "                if attempt == 0\n"
            "                else int(os.environ.get(\"CODEBOARDING_AGENT_TIMEOUT_RETRY\", \"600\"))\n"
            "            )\n",
        ),
        # (2) context budget middleware
        (
            "from agents.tools.toolkit import CodeBoardingToolkit\n",
            "from agents.tools.toolkit import CodeBoardingToolkit\n"
            f"from {MIDDLEWARE_MODULE} import ContextBudgetMiddleware\n",
        ),
        (
            "        self.agent: CompiledStateGraph = create_agent(\n"
            "            model=agent_llm,\n"
            "            tools=self.toolkit.get_agent_tools(),\n"
            "        )\n",
            "        self.agent: CompiledStateGraph = create_agent(\n"
            "            model=agent_llm,\n"
            "            tools=self.toolkit.get_agent_tools(),\n"
            "            middleware=[ContextBudgetMiddleware()],\n"
            "        )\n",
        ),
    ]
    _patch(path, marker="CODEBOARDING_AGENT_TIMEOUT_FIRST", replacements=replacements)


def patch_read_file(site: Path) -> None:
    path = site / "agents" / "tools" / "read_file.py"
    _patch(
        path,
        marker="CODEBOARDING_READ_FILE_LINES",
        replacements=[
            (
                "import logging\nfrom pathlib import Path\n",
                "import logging\nimport os\nfrom pathlib import Path\n",
            ),
            (
                "logger = logging.getLogger(__name__)\n",
                "logger = logging.getLogger(__name__)\n"
                "\n"
                "# 2brain patch: lines returned per readFile call. Stock CodeBoarding is 300;\n"
                "# repo/arch.py lowers it for small local context windows.\n"
                "_CHUNK_LINES = max(20, int(os.environ.get(\"CODEBOARDING_READ_FILE_LINES\", \"300\")))\n"
                "_HALF_CHUNK = _CHUNK_LINES // 2\n",
            ),
            (
                "        \"Returns 300 lines centered on the requested line. \"\n",
                "        f\"Returns {_CHUNK_LINES} lines centered on the requested line. \"\n",
            ),
            (
                "        if line_number < 150:\n"
                "            start_line = 0\n"
                "            end_line = min(total_lines, 300)\n"
                "        else:\n"
                "            start_line = max(0, line_number - 150)\n"
                "            end_line = min(total_lines, start_line + 300)\n"
                "            if end_line - start_line < 300 and start_line > 0:\n"
                "                potential_start = max(0, total_lines - 300)\n",
                "        if line_number < _HALF_CHUNK:\n"
                "            start_line = 0\n"
                "            end_line = min(total_lines, _CHUNK_LINES)\n"
                "        else:\n"
                "            start_line = max(0, line_number - _HALF_CHUNK)\n"
                "            end_line = min(total_lines, start_line + _CHUNK_LINES)\n"
                "            if end_line - start_line < _CHUNK_LINES and start_line > 0:\n"
                "                potential_start = max(0, total_lines - _CHUNK_LINES)\n",
            ),
        ],
    )


def patch_unique_names_save(site: Path) -> None:
    path = site / "diagram_analysis" / "diagram_generator.py"
    _patch(
        path,
        marker=UNIQUE_NAMES_MODULE,
        replacements=[
            (
                "from diagram_analysis.analysis_json import (\n",
                f"from {UNIQUE_NAMES_MODULE} import enforce_unique_names\n"
                "from diagram_analysis.analysis_json import (\n",
            ),
            (
                "        assert_scope_containment(root_analysis, sub_analyses)\n"
                "\n"
                "    def finalize_and_save(\n",
                "        assert_scope_containment(root_analysis, sub_analyses)\n"
                "        # 2brain patch: names are used as unique keys downstream.\n"
                "        renamed = enforce_unique_names(root_analysis, sub_analyses)\n"
                "        if renamed:\n"
                "            logger.warning(f\"Renamed {renamed} component(s) with duplicate names\")\n"
                "\n"
                "    def finalize_and_save(\n",
            ),
        ],
    )


def patch_name_validator(site: Path) -> None:
    _patch(
        site / "agents" / "validation.py",
        marker="validate_distinct_child_names",
        replacements=[
            (
                "    components: list[Component] = field(default_factory=list)"
                "  # For relation-only validation steps\n",
                "    components: list[Component] = field(default_factory=list)"
                "  # For relation-only validation steps\n"
                "    parent_name: str | None = None  # 2brain: name its children must not reuse\n",
            ),
            (
                "def validate_key_entities(",
                "def validate_distinct_child_names("
                "result: ComponentValidationTarget, context: ValidationContext) -> ValidationResult:\n"
                "    \"\"\"2brain patch: no child may reuse its parent's name or a sibling's.\"\"\"\n"
                f"    from {UNIQUE_NAMES_MODULE} import colliding_names\n"
                "\n"
                "    clashes = colliding_names([c.name for c in result.components], context.parent_name)\n"
                "    if not clashes:\n"
                "        return ValidationResult(is_valid=True)\n"
                "    return ValidationResult(\n"
                "        is_valid=False,\n"
                "        feedback_messages=[\n"
                "            f\"These component names are not unique: {', '.join(clashes)}. \"\n"
                "            f\"No component may reuse its parent's name ({context.parent_name!r}) or a sibling's. \"\n"
                "            \"Rename each one to say what makes it different.\"\n"
                "        ],\n"
                "    )\n"
                "\n"
                "\n"
                "def validate_key_entities(",
            ),
        ],
    )
    _patch(
        site / "agents" / "details_agent.py",
        marker="validate_distinct_child_names",
        replacements=[
            (
                "    validate_group_name_coverage,\n    validate_key_entities,\n    validate_relations,\n)\n",
                "    validate_distinct_child_names,\n"
                "    validate_group_name_coverage,\n    validate_key_entities,\n    validate_relations,\n)\n",
            ),
            (
                "            group_ids=group_ids,\n        )\n\n        architecture = self._invoke_repair_validate(",
                "            group_ids=group_ids,\n            parent_name=component.name,\n        )\n\n"
                "        architecture = self._invoke_repair_validate(",
            ),
            (
                "                validate_group_name_coverage,\n                validate_key_entities,\n            ],",
                "                validate_group_name_coverage,\n                validate_key_entities,\n"
                "                validate_distinct_child_names,\n            ],",
            ),
        ],
    )


def install_unique_names(site: Path) -> None:
    target = site / f"{UNIQUE_NAMES_MODULE}.py"
    shutil.copyfile(UNIQUE_NAMES_SOURCE, target)
    py_compile.compile(str(target), doraise=True)
    module = importlib.import_module(UNIQUE_NAMES_MODULE)
    if not hasattr(module, "enforce_unique_names"):
        sys.exit(f"PATCH FAILED: {UNIQUE_NAMES_MODULE} has no enforce_unique_names")
    print(f"installed: {target}")


def install_middleware(site: Path) -> None:
    target = site / f"{MIDDLEWARE_MODULE}.py"
    shutil.copyfile(MIDDLEWARE_SOURCE, target)
    py_compile.compile(str(target), doraise=True)
    # Import it for real: this pulls in langchain's middleware API, so an
    # incompatible langchain bump fails the build here, not mid-run.
    module = importlib.import_module(MIDDLEWARE_MODULE)
    if not hasattr(module, "ContextBudgetMiddleware"):
        sys.exit(f"PATCH FAILED: {MIDDLEWARE_MODULE} has no ContextBudgetMiddleware")
    print(f"installed: {target}")


def main() -> None:
    site = _site_packages()
    install_middleware(site)
    patch_agent(site)
    patch_read_file(site)
    install_unique_names(site)
    patch_unique_names_save(site)
    patch_name_validator(site)
    print("codeboarding patches applied")


if __name__ == "__main__":
    main()
