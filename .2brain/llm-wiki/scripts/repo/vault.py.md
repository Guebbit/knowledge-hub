---
source: scripts/repo/vault.py
source_sha256: 685f72691fc41dfe71f1fb4f9127ccdf7a66a950b3cf7189bfb1f6c048c8bb4a
context_sha256: 01986b05f655ef201d0cdc2b1a48650ae30d1845320ecb27e152258c7c723682
generated_at: 2026-12-09T00:13:40.213610+00:00
model: claude-code:claude-sonnet-5-5
---

# scripts/repo/vault.py

## Purpose
Shared helpers for mirroring 2brain-generated Markdown into an Obsidian vault. Both the module layer (`scripts/repo/modules.py`) and the architecture layer (`scripts/repo/arch.py`) write pages into `vault/Projects/<repo-name>/Generated/...`. This file holds the logic they share: vault detection, repo naming, and copy-and-prune of Markdown directories.

## Key elements
- `vault_available(vault_path)`: returns True if the path is a directory and either contains `.obsidian/` or contains any folder named in `FOLDERS` (from `scripts/shared/config.py`). This tells a real vault apart from an empty bind mount.
- `repo_display_name(repo_path)`: takes the basename of the git `origin` remote URL, with trailing `/` and `.git` stripped. If there is no usable remote, it falls back to the resolved directory name.
- `prune_markdown(directory, keep)`: deletes every `*.md` in `directory` whose name is not in `keep`. It returns the removed names.
- `mirror_markdown_tree(source, destination)`: creates `destination` if needed, copies every `*.md` from `source` with `shutil.copy2`, then prunes stale pages. The destination ends up an exact reflection of the source's Markdown pages. It returns `destination`.
- `mirror_layer(source, repo_path, vault_path, subdir, label)`: the main entry point for layers.
  - It raises `FileNotFoundError("<label> not generated yet: ...")` if `source` is missing or has no `.md` files.
  - It creates `Projects/<repo>/Notes/`.
  - It mirrors `source` into `Projects/<repo>/Generated/<subdir>/`.

## Relationships
- `scripts/repo/modules.py` and `scripts/repo/arch.py` are the two layers named in the docstring as users of these helpers.
- `scripts/repo.py` is referenced in the `vault_available` docstring: its `_resolve_mirror_vault` turns mirroring on by default, which is why `vault_available` has to check for a real vault.
- Imports `FOLDERS` from `scripts/shared/config.py`, the standard 2brain folder names used as a vault marker.
- Also imports the `git` helper module from the `repo` package, using its `output` function to read the origin URL.

## Notes
- Only `*.md` files directly in the directory are handled. Subdirectories are not copied or pruned (`glob("*.md")` is not recursive).
- Pruning removes any `.md` file in the destination that is not in the source, so hand-written pages must not go in `Generated/`. `mirror_layer` creates a separate `Notes/` folder for those, and 2brain never writes into it.
- `Notes/` is created only after the source-pages check passes.
