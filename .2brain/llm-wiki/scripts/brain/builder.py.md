---
source: scripts/brain/builder.py
source_sha256: e250e90a1ec17e414e3d499421ae9f1a68f8d8c5e9251e49bf2c6ace1ce8ccfb
context_sha256: a9f257cf54312aba4a3459d20d5a80103d5278a1ba73f4fa131afea1142260ae
generated_at: 2026-12-09T00:05:22.707907+00:00
model: claude-code:claude-sonnet-5-5
---

# scripts/brain/builder.py

## Purpose
Holds the prompts and note-construction logic for the Obsidian "second-brain" note generator. It defines what a finished note looks like (body rules, TITLE/TAGS trailer, YAML frontmatter). It doesn't know which provider is used or where source content comes from. To change note structure or style, edit the prompts and `build_frontmatter()` here.

## Key elements
- **Prompt constants**: `_RULES` is the shared rule block. It is embedded by f-string at import time. `_GENERATE_PROMPT`, `_DIGEST_PROMPT`, `_GENERATE_WITH_CONTEXT_PROMPT` and `_DIGEST_SUBTOPIC_PROMPT` keep `{{placeholder}}` fields for a later `.format()`. `_PLAN_PROMPT` and `_LINK_PROMPT` are plain strings.
- **`Generated`** (NamedTuple): `body`, `tags`, `title` (may be `None`), and `target`, the `LlmTarget` that actually answered.
- **`generate_note(topic, target, vault_titles)`**: writes a note from scratch.
- **`digest_note(source, target, prompt, vault_titles)`**: restructures existing content into a note.
- **`generate_note_with_context(subtopic, context, target, vault_titles)`**: writes a subtopic note that knows its parent topic.
- **`digest_subtopic(subtopic, source, target, prompt, vault_titles)`**: extracts and expands one subtopic from source content.
- **`plan_notes(content, target, n)`**: asks the LLM for a JSON array of subtopic titles (`exactly n`, or "3 to 6" if `n` is unset). It returns `(titles, target_used)`.
- **`link_note(body, vault_titles, target)`**: asks the LLM to add `[[wikilinks]]` to an existing body. It returns `(body, target_used)`.
- **`build_frontmatter(title, tags, folder)`**: builds the YAML block with title, tags, created date (today) and folder. Tags default to `general` if empty.
- **Helpers**:
  - `_yaml_quote` escapes `\` and `"` and double-quotes a YAML scalar.
  - `_build_extra` formats the optional `--prompt` text.
  - `_build_vault_context` builds the existing-notes list for linking.
  - `_generate` calls the LLM and parses the result.
  - `_strip_field` and `_parse_response` pull `TAGS:` and `TITLE:` off the end of the response.

## Relationships
- **`scripts/shared/providers.py`**: supplies `LlmTarget` and `call_llm`. Every LLM call here goes through `call_llm(prompt, target)`, which returns `(text, used_target)`.
- **`scripts/main.py`**: the neighbor graph links it to this file. This file never imports it, so it is presumably the caller of the public API. The code doesn't show how it calls it. The `--prompt` and `--link` option names in the helper docstrings suggest they come from its CLI.
- **`namedtuple`**: the graph's neighbor entry for the named-tuple base class that `Generated` is built on (`NamedTuple`, imported from `typing`).

## Notes
- **Target threading**: every call returns the `LlmTarget` that answered, which can differ after a credential fallback. Callers should pass that target into the next call so the fallback sticks.
- **Two-stage formatting**: in the f-string prompts, `{_RULES}` is filled at import time and `{{name}}` becomes `{name}` for `.format()` at call time. Adding a literal brace to those prompts, or to `_RULES` where it is embedded, needs care.
- **Parse order**: `_parse_response` strips `TAGS` first, then `TITLE`, because TITLE is the second-to-last line. `_strip_field` matches `\n{field}:` at the end of the text, case-insensitively. Tags are lowercased.
- **`plan_notes`**: strips ```` ``` ```` fences before `json.loads`. It raises if the model returns invalid JSON.
- **Titles in frontmatter**: `_yaml_quote` exists because LLM-suggested titles may contain `"`, which would break the frontmatter. The `folder` value is written unquoted.
