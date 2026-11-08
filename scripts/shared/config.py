"""
All configuration comes from environment variables.
In Docker, docker-compose.yml injects them automatically.
Outside Docker (host runs), load_dotenv reads .env directly.
"""
import os
from pathlib import Path

try:
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).resolve().parent.parent / ".env")
except ImportError:
    pass  # inside Docker env vars are already present — dotenv not needed

# --- Presets -----------------------------------------------------------------

# Parse all PRESET_* env vars into a dict of (provider, model) tuples.
# e.g. PRESET_DEEP=openai:gpt-4o
#   → PRESETS["deep"] = ("openai", "gpt-4o")
PRESETS: dict[str, tuple[str, str]] = {}
for _k, _v in os.environ.items():
    if _k.startswith("PRESET_") and ":" in _v:
        # partition(":") splits on the FIRST colon only → ("anthropic", ":", "model")
        _prov, _, _mod = _v.partition(":")
        # _k[7:] strips the "PRESET_" prefix (7 chars)
        PRESETS[_k[7:].lower()] = (_prov.lower(), _mod)

# Which preset is active when no --preset flag is passed
DEFAULT_PRESET: str = os.getenv("DEFAULT_PRESET", "fast").lower()

# Resolve active provider and model from the default preset.
# Falls back to local Ollama with a small model if DEFAULT_PRESET isn't defined.
# The comma-assignment unpacks the (provider, model) tuple in one line.
PROVIDER: str
MODEL: str
PROVIDER, MODEL = PRESETS.get(DEFAULT_PRESET, ("ollama", "qwen3:8b"))

# --- Ollama connection -------------------------------------------------------
#
# OLLAMA_BASE_URL is shared by two consumers with incompatible URL expectations:
#
#   graphify (external library) — uses an OpenAI-compatible client internally,
#     which constructs endpoints by appending to the base URL, so it needs /v1:
#       http://ollama:11434/v1  →  .../v1/chat/completions  ✓
#
#   Our scripts (providers.py) — call Ollama's native REST API at /api/generate.
#     The /v1 prefix must NOT be present here:
#       http://ollama:11434      →  .../api/generate         ✓
#       http://ollama:11434/v1   →  .../v1/api/generate      ✗ (404)
#
# Solution: .env stores OLLAMA_BASE_URL with /v1 so graphify works, and we strip
# it here before our code uses it. rstrip("/") removes a trailing slash first so
# removesuffix("/v1") matches regardless of trailing slashes.
OLLAMA_URL     = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434").rstrip("/").removesuffix("/v1")
OLLAMA_NUM_CTX = int(os.getenv("OLLAMA_NUM_CTX", "32768"))  # env vars are strings — int() converts
OLLAMA_TIMEOUT = int(os.getenv("OLLAMA_TIMEOUT", "600"))

# --- Claude Code CLI ----------------------------------------------------------

# Seconds to wait for `claude -p` to return. Same default as OLLAMA_TIMEOUT.
CLAUDE_CODE_TIMEOUT = int(os.getenv("CLAUDE_CODE_TIMEOUT", "600"))

# --- GitHub Copilot CLI -------------------------------------------------------

# Seconds to wait for `copilot -p` to return. Same default as OLLAMA_TIMEOUT.
COPILOT_CLI_TIMEOUT = int(os.getenv("COPILOT_CLI_TIMEOUT", "600"))

# --- Vault ------------------------------------------------------------------

VAULT_PATH = Path(
    os.getenv("VAULT_PATH", str(Path(__file__).resolve().parent.parent / "vault"))
)
FOLDERS = ["Inbox", "Guides", "Troubleshooting", "Projects", "Reference"]

# --- Model files (Whisper etc.) ---------------------------------------------

MODELS_PATH = Path(
    os.getenv("MODELS_PATH", str(Path.home() / ".models"))
)
# set not list — membership checks (ext in AUDIO_EXTENSIONS) are O(1) on sets, O(n) on lists
AUDIO_EXTENSIONS = {".mp3", ".mp4", ".wav", ".m4a", ".webm", ".ogg", ".flac"}

# --- Generated paths (2brain) ------------------------------------------------
#
# OUT_DIR is the root of everything 2brain writes into a target repository, and
# the single place to change that name. It is named after the tool that owns it:
# 2brain writes execution, memory, index, context and wiki artifacts here,
# CodeBoarding writes arch/, and graphify gets the nested subdirectory below.
OUT_DIR = ".2brain"

# Not derived from OUT_DIR — hand-rename through these if either ever changes.
SCOPE_FILE = ".2brainignore"
STATE_FILE = ".2brain-state.json"

# graphify's own output, nested so third-party artifacts stay visibly separate
# from ours. graphify resolves this from the GRAPHIFY_OUT env var (read once at
# import time in graphify/paths.py), so repo.py exports it for every graphify
# subprocess instead of moving files around after the fact.
#
# The basename must stay "graphify-out". graphify injects
# basename(GRAPHIFY_OUT) into its own scan-skip set so it never re-ingests its
# output as source — meaning a basename like "graph" would silently drop every
# graph/ directory in the *target* repo from extraction.
GRAPHIFY_OUT = f"{OUT_DIR}/graphify-out"

# Where each layer writes, relative to the target repo root. One literal each,
# so renaming a layer directory is a one-line change here.
GRAPH_JSON = f"{GRAPHIFY_OUT}/graph.json"
LLM_WIKI_DIR = f"{OUT_DIR}/llm-wiki"
MODULES_DIR = f"{OUT_DIR}/modules"
ARCH_DIR = f"{OUT_DIR}/arch"
# Opt-in visual map (`2brain map`): Floorplan's output.
MAP_DIR = f"{OUT_DIR}/map"
# Where the pinned Floorplan checkout lives. Outside the repo and outside MAP_DIR
# on purpose: Floorplan's scripts may write MAP_DIR, so the code they run from
# must not be under it. The wrapper mounts a per-user host cache here, read-write
# for the fetch step and read-only for the run step.
FLOORPLAN_CACHE_DIR = os.getenv("FLOORPLAN_CACHE_DIR", "/floorplan")

# Single source of truth for "what 2brain generates". Everything that must ignore
# generated files derives from these two constants instead of hardcoding its own
# copy: the git staleness pathspecs, _is_generated_path(), and the wiki's
# documentable-file filter. Add a generated location once, here.
#
# .codeboarding/ is CodeBoarding's native working/baseline dir written by
# `2brain arch` (analysis.json + rendered Markdown). Its indexed copy lives under
# OUT_DIR/arch/; the .codeboarding/ dir itself is machine-owned and must be
# ignored by staleness checks and never documented by the wiki.
# .claude/ is deliberately absent: 2brain's Claude integration is a managed block
# in CLAUDE.md and nothing else, so a target repo's .claude/ is entirely
# hand-written config — edits there are real repo changes.
GENERATED_DIR_PREFIXES = (f"{OUT_DIR}/", ".cursor/", ".codeboarding/")
# .graphifyignore, .gitattributes and .gitignore carry a 2brain-managed block
# (see repo/injection.py), so regenerating them must not count as the repo
# changing — same rule as CLAUDE.md, which likewise mixes managed and
# hand-written content. .2brainignore (SCOPE_FILE) is deliberately NOT here: a
# scope change is a real reason to re-run the wiki, even though 2brain itself
# offers to write it.
GENERATED_FILES = (
    "CLAUDE.md",
    ".github/copilot-instructions.md",
    ".graphifyignore",
    ".gitattributes",
    ".gitignore",
)

# Directories graphify must never ingest as source. graphify only self-prunes
# the one directory it writes to (GRAPHIFY_OUT, by basename), so everything
# generated outside it — our Markdown, CodeBoarding's working dir — would be
# extracted back into the graph, feeding generated prose into the next
# generation of it. injection.py writes whichever of these git does not already
# exclude into the target's .graphifyignore, and writes no file when git covers
# them all (.codeboarding/ is in our own managed .gitignore block, so in
# practice only OUT_DIR reaches .graphifyignore, and only where it is committed).
GRAPHIFY_IGNORE_DIRS = (OUT_DIR, ".codeboarding")
