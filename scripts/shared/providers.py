"""
LLM provider adapters.

call_llm() is the only public entry point — everything else is private (_underscore).
It dispatches to the right adapter via _ADAPTERS, a dict defined at the bottom of
this file. To add a new provider: write a _call_X function, add it to _ADAPTERS below.
Then use it via a preset in .env: PRESET_X=yourprovider:some-model

The provider and model travel with each call as an LlmTarget. Nothing here reads
or writes module-level state, so two layers can run on different models in one
process without stepping on each other.
"""
import json
import os
import re
import subprocess
import tempfile
from collections.abc import Callable
from dataclasses import dataclass

from shared import config
from shared.config import (
    CLAUDE_CODE_TIMEOUT,
    COPILOT_CLI_TIMEOUT,
    OLLAMA_NUM_CTX,
    OLLAMA_TIMEOUT,
    OLLAMA_URL,
)
from shared.utils import UserError

# Hard cap on response length in tokens, shared by every provider so behavior is
# identical regardless of backend (1 token ≈ 0.75 words).
_MAX_TOKENS = 4096


@dataclass(frozen=True)
class LlmTarget:
    """Which provider and model a call runs on. Immutable: a fallback is a new value."""

    provider: str
    model: str


class LlmError(UserError):
    """An LLM call failed in a way the user should read about (missing CLI, bad exit, timeout)."""


class MissingCredential(LlmError):
    """The target's provider has no usable credential. Carries the user-facing reason."""


# Token env vars the Copilot CLI reads, in the order it checks them. The `gh`
# login token (gho_...) or a fine-grained PAT with "Copilot Requests" works —
# classic ghp_ tokens are NOT accepted. Setup: docs/tokens.md.
_COPILOT_TOKEN_ENV_KEYS = ("COPILOT_GITHUB_TOKEN", "GH_TOKEN", "GITHUB_TOKEN")

# Why each credentialed provider can't run, keyed by provider. The check is the
# env var(s) that must be non-empty; the text is what the user is told.
_CREDENTIAL_ENV_KEYS: dict[str, tuple[str, ...]] = {
    "anthropic": ("ANTHROPIC_API_KEY",),
    "openai": ("OPENAI_API_KEY",),
    "copilot-cli": _COPILOT_TOKEN_ENV_KEYS,
    "claude-code": ("CLAUDE_CODE_OAUTH_TOKEN",),
}
_CREDENTIAL_HELP: dict[str, str] = {
    "anthropic": "ANTHROPIC_API_KEY not set — add it to .env",
    "openai": (
        "OPENAI_API_KEY not set — add it to .env. Get a key from one of:\n"
        "  • OpenAI:            https://platform.openai.com/api-keys  (leave OPENAI_BASE_URL empty)\n"
        "  • Azure AI Foundry:  https://ai.azure.com  (set OPENAI_BASE_URL to your deployment URL)\n"
        "Note: GitHub Models is retired and GitHub Copilot is not an OpenAI-compatible API."
    ),
    "copilot-cli": (
        "No Copilot token found — set COPILOT_GITHUB_TOKEN in .env to the output of "
        "`gh auth token`, or to a fine-grained PAT with the \"Copilot Requests\" "
        "permission. Classic ghp_ tokens are not accepted. See docs/tokens.md."
    ),
    "claude-code": (
        "CLAUDE_CODE_OAUTH_TOKEN not set — run `claude setup-token` on the host "
        "and put the printed token in .env (it uses your Claude subscription)."
    ),
}


def credential_problem(provider: str) -> str | None:
    """Why `provider` can't run for lack of a credential, or None when it can (or needs none)."""
    keys = _CREDENTIAL_ENV_KEYS.get(provider)
    if keys is None or any(os.getenv(key) for key in keys):
        return None
    return _CREDENTIAL_HELP[provider]


def local_fallback_target() -> LlmTarget:
    """The local target used when a cloud credential is missing: the `fast` preset, else Ollama."""
    return LlmTarget(*config.PRESETS.get("fast", ("ollama", "qwen3:8b")))


def _fallback_target(reason: str) -> LlmTarget:
    """Pure choice of where to fall back to; `reason` is why, for the caller to show.

    Kept separate from call_llm so the decision can change (or be prompted at the
    CLI edge, see shared.cli.confirm_fallback) without touching the retry loop.
    """
    del reason
    return local_fallback_target()


def call_llm(prompt: str, target: LlmTarget) -> tuple[str, LlmTarget]:
    """Dispatch the prompt to `target`'s provider; return (response, target actually used).

    A missing credential falls back to the local target and retries once. The
    returned target is the fallback in that case, so the caller passes it to later
    calls instead of re-discovering the same missing key on each one.
    """
    adapter = _ADAPTERS.get(target.provider, _call_ollama)
    try:
        return adapter(prompt, target.model), target
    except MissingCredential as exc:
        fallback = _fallback_target(str(exc))
        print(f"\nWarning  : {exc}")
        print(f"Auto     : falling back to {fallback.provider}:{fallback.model}")
        return _ADAPTERS.get(fallback.provider, _call_ollama)(prompt, fallback.model), fallback


def _require_credential(provider: str) -> None:
    """Raise MissingCredential when `provider` has no credential configured."""
    problem = credential_problem(provider)
    if problem:
        raise MissingCredential(problem)


# --- Adapters ----------------------------------------------------------------
# Leading underscore = private. Don't call these directly from other modules.
# Each does a lazy import where the library is optional — a missing package only
# matters when that provider is actually used.

def _call_ollama(prompt: str, model: str) -> str:
    import requests
    try:
        # requests.post() sends an HTTP POST to the Ollama REST API.
        # json= serialises the dict to JSON and sets Content-Type: application/json automatically.
        # https://requests.readthedocs.io/en/latest/api/#requests.post
        res = requests.post(
            f"{OLLAMA_URL}/api/generate",  # native Ollama endpoint (NOT OpenAI-compatible)
            json={
                "model": model,
                "prompt": prompt,
                "stream": False,              # wait for the full response, not token-by-token
                "options": {"num_ctx": OLLAMA_NUM_CTX},
            },
            timeout=OLLAMA_TIMEOUT,           # seconds before giving up (large models are slow)
        )
        # raise_for_status() does nothing on 2xx; raises requests.HTTPError on 4xx/5xx
        res.raise_for_status()
        # res.json() parses the JSON response body into a Python dict
        return res.json()["response"]
    except requests.exceptions.ConnectionError as exc:
        raise LlmError(
            f"Cannot reach Ollama at {OLLAMA_URL}.\n"
            "  • If you meant to use a cloud model, pick a cloud preset instead, e.g.:\n"
            "      REPO_PRESET_GRAPH=deep  (with OPENAI_API_KEY set in .env)\n"
            "      or run:  2brain graph <repo> --preset deep\n"
            "  • If you really want local Ollama, it must be running with the model pulled:\n"
            "      docker compose -f docker-compose.windows.yml up -d ollama\n"
            "    (note: local Ollama needs a machine with a supported GPU)."
        ) from exc
    except requests.exceptions.HTTPError as exc:
        raise LlmError(f"Ollama returned HTTP {exc.response.status_code}") from exc


def _call_anthropic(prompt: str, model: str) -> str:
    try:
        import anthropic
    except ImportError as exc:
        raise LlmError("anthropic package not installed — run: pip install anthropic") from exc

    _require_credential("anthropic")

    # anthropic.Anthropic() creates a stateless API client; the key is sent as a header on each request
    # https://docs.anthropic.com/en/api/client-sdks
    client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
    msg = client.messages.create(
        model=model,
        max_tokens=_MAX_TOKENS,   # Anthropic requires an explicit cap
        messages=[{"role": "user", "content": prompt}],
    )
    # .content is a list of content blocks (text, images, tool calls...) — [0] is always the text reply
    return msg.content[0].text


def _call_openai(prompt: str, model: str) -> str:
    try:
        from openai import OpenAI
    except ImportError as exc:
        raise LlmError("openai package not installed — run: pip install openai") from exc

    _require_credential("openai")

    # base_url lets the OpenAI client talk to any OpenAI-compatible server, not just api.openai.com
    # (e.g. GitHub Models, Azure OpenAI, vLLM, LM Studio)
    base_url = os.getenv("OPENAI_BASE_URL") or "https://api.openai.com/v1"
    client = OpenAI(api_key=os.environ["OPENAI_API_KEY"], base_url=base_url)
    res = client.chat.completions.create(
        model=model,
        max_tokens=_MAX_TOKENS,   # keep the response cap identical across providers
        messages=[{"role": "user", "content": prompt}],
    )
    # .choices is a list of candidate completions (usually 1); [0] is the first/only one
    return res.choices[0].message.content


def _run_cli(cmd: list[str], *, name: str, hint: str, timeout: int, cwd: str | None = None) -> subprocess.CompletedProcess[str]:
    """Run a provider CLI, turning "not installed" and "too slow" into LlmError.

    Exit-code handling stays with each adapter: the copilot one has to tell an
    auth failure from any other non-zero exit.
    https://docs.python.org/3/library/subprocess.html#subprocess.run
    """
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, cwd=cwd)
    except FileNotFoundError as exc:
        raise LlmError(f"{name} CLI not found on PATH — {hint}") from exc
    except subprocess.TimeoutExpired as exc:
        raise LlmError(f"{name} CLI timed out after {timeout}s") from exc


def _call_claude_code(prompt: str, model: str) -> str:
    """Route through the `claude` CLI instead of the Anthropic API.

    Authenticates with CLAUDE_CODE_OAUTH_TOKEN (a `claude setup-token` token on
    your Claude subscription) — no ANTHROPIC_API_KEY needed, no per-token API billing. Trade-off: spawns a
    fresh CLI process per call and is slower than a direct API request.
    """
    res = _run_cli(
        ["claude", "-p", prompt, "--model", model, "--output-format", "json"],
        name="claude",
        hint="install Claude Code: https://docs.claude.com/claude-code",
        timeout=CLAUDE_CODE_TIMEOUT,
    )
    payload = _parse_claude_json(res.stdout)
    if res.returncode != 0 or payload.get("is_error"):
        raise LlmError(f"claude CLI exited {res.returncode}: {_claude_failure_detail(res, payload)}")

    if "result" not in payload:
        raise LlmError("claude CLI returned unexpected output — could not parse 'result' field")
    return payload["result"]


def _parse_claude_json(stdout: str) -> dict:
    """The `--output-format json` envelope, or {} when stdout is not that JSON object."""
    try:
        payload = json.loads(stdout)
    except json.JSONDecodeError:
        return {}
    return payload if isinstance(payload, dict) else {}


def _claude_failure_detail(res: subprocess.CompletedProcess[str], payload: dict) -> str:
    """Why a `claude -p` call failed, from both streams.

    Why both: in JSON mode the real error is the envelope's `result` on stdout.
    Stderr alone can hold only a harmless warning (e.g. `unrecognized_model`
    from a CLI older than the model), which then reads like the cause.
    """
    stdout_reason = payload.get("result") or res.stdout.strip()[-2000:]
    parts = [
        f"result: {stdout_reason}" if stdout_reason else "",
        f"api_error_status: {payload['api_error_status']}" if payload.get("api_error_status") else "",
        f"stderr: {res.stderr.strip()}" if res.stderr.strip() else "",
    ]
    return " | ".join(p for p in parts if p) or "no output on stdout or stderr"


def _call_copilot_cli(prompt: str, model: str) -> str:
    """Route through the `copilot` CLI instead of a paid API key.

    Uses the GitHub Copilot subscription behind the token in COPILOT_GITHUB_TOKEN
    (or GH_TOKEN / GITHUB_TOKEN) — no per-token API billing, but each call draws
    on the plan's request allowance (premium requests for premium models).

    Security: 2brain feeds untrusted repository content into prompts, so this must
    stay a hermetic text-only completion. We whitelist a non-existent tool via
    --available-tools, which disables every real tool (shell/write/web-fetch/MCP),
    run in an isolated temp cwd, and disable built-in MCPs and repo custom
    instructions. With no tools exposed there is nothing to approve, so the
    non-interactive call cannot hang waiting for a confirmation prompt.
    """
    _require_credential("copilot-cli")

    cmd = [
        "copilot", "-p", prompt,
        "--model", model,                 # e.g. "auto" lets Copilot pick a model
        "--silent",                       # print only the agent response (for scripting)
        "--no-color",
        "--log-level", "none",
        "--available-tools", "none",      # whitelist a bogus tool → disables all real tools
        "--disable-builtin-mcps",         # no GitHub MCP round-trips
        "--no-custom-instructions",       # ignore the target repo's AGENTS.md / CLAUDE.md
    ]
    res = _run_cli(
        cmd,
        name="copilot",
        hint="install it: npm install -g @github/copilot (needs Node 22+)",
        timeout=COPILOT_CLI_TIMEOUT,
        cwd=tempfile.gettempdir(),        # never let it scan the target repo
    )

    if res.returncode != 0:
        stderr = res.stderr.strip()
        # An expired/missing/wrong-scope token surfaces as an auth error — let call_llm fall back.
        if "authentic" in stderr.lower() or "no authentication" in stderr.lower():
            raise MissingCredential(f"copilot CLI authentication failed: {stderr}")
        raise LlmError(f"copilot CLI exited {res.returncode}: {stderr}")

    text = re.sub(r"\x1b\[[0-9;]*m", "", res.stdout).strip()
    if not text:
        raise LlmError("copilot CLI returned an empty response")
    return text


# Dispatch table — maps provider names to their adapter functions.
# Defined here (after the functions) so all names are already in scope.
# Add a new provider by adding one line here + a _call_X function above.
_ADAPTERS: dict[str, Callable[[str, str], str]] = {
    "ollama":      _call_ollama,
    "anthropic":   _call_anthropic,
    "openai":      _call_openai,
    "claude-code": _call_claude_code,
    "copilot-cli": _call_copilot_cli,
}
