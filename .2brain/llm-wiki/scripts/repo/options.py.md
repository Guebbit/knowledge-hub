---
source: scripts/repo/options.py
source_sha256: 7d394d697873a68674c784e9023e2d55b2a89483dd14530a65019020af81be44
context_sha256: ee9be0eadf5fd2d9496e9359fe7e142d16a4547c8887496252f941d0dcf15435
generated_at: 2026-12-09T00:12:12.910863+00:00
model: claude-code:claude-sonnet-5-5
---

# scripts/repo/options.py

## Purpose
Defines the run options shared by the `wiki`, `arch` and `all` commands, and resolves three choices before a run starts: the AI target, whether to mirror into the vault, and (per the module docstring) which layer targets to use. Only the first two resolvers are present in this file.

## Key elements
- `RunOptions` — frozen dataclass with `ai_target`, `force_all`, `plan_only`, `mirror_vault` and `mirror_explicit`. The LLM target is passed separately. `mirror_explicit` is true when mirroring was requested by name, which makes a missing source fatal.
- `resolve_mirror_vault(flag)` — returns `(mirror, explicit)`. Precedence:
  1. An explicit `--mirror-vault` / `--no-mirror-vault` flag.
  2. `REPO_MIRROR_VAULT` from the environment. `0/false/no/off` means off and `1/true/yes/on` means on. Both count as explicit.
  3. Auto-detection with `vault_available(config.VAULT_PATH)`, which is not explicit.
- `resolve_ai_target(cli_target)` — picks the AI target. Precedence:
  1. `--ai-target`.
  2. `REPO_AI_TARGET`.
  3. An interactive prompt.
  4. `"neutral"` when `can_prompt()` is false.
- `_validated_ai_target(value, source)` — checks the value against `AI_TARGETS`. It raises `UserError` naming the source (`--ai-target` or `REPO_AI_TARGET`) and the allowed values.
- `_prompt_ai_target()` — prints a numbered menu and loops until it gets a valid answer. The answer can be a number or a name. On EOF or Ctrl-C it falls back to `"neutral"`.
- `_AI_TARGET_PROMPT`, `_ENV_TRUE`, `_ENV_FALSE` — constants for the menu (claude, copilot, cursor, neutral) and for the env-var values.

## Relationships
- Imports `AI_TARGETS` from `scripts/repo/injection.py` and validates AI targets against it.
- Imports `vault_available` from `scripts/repo/vault.py` for mirror auto-detection.
- Imports `can_prompt` from `scripts/shared/cli.py` to decide whether prompting is possible, and `UserError` from `scripts/shared/utils.py` for invalid input.
- `scripts/repo.py` and `scripts/repo/commands.py` are graph neighbors. Nothing in this file shows how they call it. Given the names, they likely build `RunOptions` and call the resolvers, but that is not visible here.
- `tests/test_all_map_step.py` is a graph neighbor. This file doesn't show what it tests.

## Notes
- An invalid `REPO_AI_TARGET` raises an error. An unrecognized `REPO_MIRROR_VAULT` value is not an error. It falls through to auto-detection.
- Prompt-related messages are printed to stdout. The non-interactive default to `neutral` prints a hint about `--ai-target` and `REPO_AI_TARGET`.
- The vault path comes from `VAULT_PATH` in the shared `config` module, which is imported but is not a graph neighbor.
