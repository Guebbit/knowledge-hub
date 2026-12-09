---
source: scripts/shared/model_size.py
source_sha256: d61dbd744e5d19c5411acec90f3ef1b1f23ec310950356a4f166a434a3e3e581
context_sha256: d891c8e547d493dfe478ffa987870b1a552d2166dbf8ff8e5a7213bcf05920c1
generated_at: 2026-12-09T00:14:16.265687+00:00
model: claude-code:claude-sonnet-5-5
---

# scripts/shared/model_size.py

## Purpose
Warns when a local LLM is too small for the wiki output to be trusted. Small models invent symbols and relationships more often, and the validator can only send a page back once, so an early warning is cheaper than a wiki full of flagged pages. Size is read from the model name only (e.g. `qwen3:8b`, `llama3.1:70b`).

## Key elements
- `WEAK_MODEL_BELOW_BILLIONS` (`14.0`): size threshold in billions of parameters. Models below it count as weak.
- `parse_param_billions(model)`: returns the parameter count in billions found in a model name, or `None` if the name has no size. It lowercases the name and tries the MoE pattern first (`8x7b` gives 8 × 7 = 56), then the dense pattern (`8b`, `0.5b`, `70B`).
- `is_weak_model(target)`: `True` only when the provider is `ollama` and the parsed size is below the threshold.
- `weak_model_warning(target)`: returns a warning string naming the model and recommending a `14B+` model, or `None` if the model isn't weak.
- `_MOE_SIZE` / `_DENSE_SIZE`: regexes. Each has a lookbehind that rejects a match preceded by a word character or `.`, and a lookahead that rejects a match followed by a letter. So `a3b` and `1.5b` fragments, and tokens like `8bit`, don't match.

## Relationships
- Imports `LlmTarget` from `scripts/shared/providers.py` and reads its `provider` and `model` fields.
- `scripts/repo/llm_wiki.py` is a graph neighbor, presumably the consumer that surfaces the warning. Its code isn't shown here.
- `tests/test_model_size.py` is the test file for this module.

## Notes
- Only the `ollama` provider is checked. Other providers never produce a warning, because their model names are not trusted to carry a parameter count.
- A name with no size, such as `llama3` or `mistral`, gets no warning.
- If the name contains several size-like tokens, only the first match is used, and any MoE match takes priority over a dense one.
- The size comes purely from regex matching on the name. The code does not check the model's real size.
