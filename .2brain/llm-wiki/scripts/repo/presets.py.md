---
source: scripts/repo/presets.py
source_sha256: d00264062248453fa20207a9e38aa612829cd16778ab3a03222f3204e5260973
context_sha256: 8e6f3c23b01461540889df6368cd911c949ad267028ffd0433933e045ace7b2c
generated_at: 2026-12-09T00:12:23.731830+00:00
model: claude-code:claude-sonnet-5-5
---

# scripts/repo/presets.py

## Purpose
Resolves which `(provider, model)` pair a processing layer (graph, wiki, arch) runs on. A preset is a named `provider:model` entry defined in `.env` as `PRESET_<NAME>=...`. Resolution order is the `--preset` argument, then the layer's env var chain, then the active default.

## Key elements
- `GRAPH_PRESET_KEYS` is `("REPO_PRESET_GRAPH",)`.
- `WIKI_PRESET_KEYS` is `("REPO_PRESET_WIKI", *GRAPH_PRESET_KEYS)`.
- `ARCH_PRESET_KEYS` is `("REPO_PRESET_ARCH", *WIKI_PRESET_KEYS)`. Each layer checks its own env var first, then falls back to the broader ones, so setting only `REPO_PRESET_GRAPH` configures every layer.
- `resolve_preset(name, env_keys=GRAPH_PRESET_KEYS) -> LlmTarget` does the lookup:
  1. It uses `name` if given. Otherwise it takes the first non-empty env var in `env_keys`.
  2. It lowercases the result.
  3. If the result is empty, it returns `LlmTarget(config.PROVIDER, config.MODEL)`.
  4. If the name is not in `config.PRESETS`, it raises `UserError` with a hint to add `PRESET_<NAME>=provider:model` to `.env`.
  5. Otherwise it returns `LlmTarget(*config.PRESETS[preset_name])`.

## Relationships
- `scripts/shared/providers.py` defines `LlmTarget`, which `resolve_preset` constructs and returns.
- `scripts/shared/utils.py` defines `UserError`, which is raised for an undefined preset.
- `scripts/repo.py` is a graph neighbor, but this file doesn't show how it uses these functions. Presumably it passes the `--preset` value and a layer's key tuple to `resolve_preset`.

## Notes
- Preset names are lowercased before lookup. The error message shows the name uppercased for the `PRESET_<NAME>` hint.
- Empty env var values are skipped, so an unset or blank variable falls through to the next key.
- `env_keys` defaults to the graph keys.
