---
source: patches/graphify/apply.py
generated_at: 2026-12-09T00:04:15.551339+00:00
model: claude-code:claude-sonnet-5-5
---

# patches/graphify/apply.py

## Purpose
Build-time patch script that edits the pinned `graphifyy==0.9.13` package after it is installed. It is run by the scripts image's Dockerfile with that image's interpreter. It changes the installed graphify package's `dedup.py` so that same-ID nodes extracted from different source files are collapsed without losing metadata, and so graphify stops recommending a harmful workaround.

## Key elements
- `_MARKER` (`"2brain patch"`): idempotency check. If the target file already contains it, the patch is skipped.
- `_OLD`: the exact original text of the pre-dedup block in `deduplicate_entities()`. It is the anchor.
- `_NEW`: the replacement block. It does three things:
  - On a same-ID, different-`source_file` collision, it copies `source_location`, `source_url`, `captured_at`, `author` and `contributor` onto the surviving node when the survivor lacks them.
  - It counts collisions.
  - It prints one summary note to stderr instead of the per-collision WARNING.
- `_site_packages()`: imports `graphify` and returns the directory above its package directory.
- `_patch(path)`: does the replacement, in this order:
  - Prints "already patched" and returns if the marker is present.
  - Exits with `PATCH FAILED` unless the anchor appears exactly once.
  - Replaces `_OLD` with `_NEW`.
  - Re-checks that the marker is present.
  - Writes the file and runs `py_compile.compile(..., doraise=True)`.
- `main()`: patches `<site-packages>/graphify/dedup.py` and prints `graphify patch applied`.

## Relationships
The graph lists only a self-referential neighbor (`patches_graphify_apply_py_path`), so no other file interactions are visible in the code. The script operates on the installed `graphifyy` package rather than on other files in this repository.

## Notes
- Failure is deliberate. If a graphifyy upgrade moves or changes the anchor text, the build fails with the anchor printed. Update `_OLD` and `_NEW` when bumping the pin.
- The reason for the patch is that graphify's cross-file edge detection only sees files within one `extract` run. The upstream advice to extract per subfolder and run `graphify merge-graphs` would drop every edge between files in different subfolders. The docstring says edges reference the shared ID, so collapsing duplicates removes no edges.
- Only the five listed metadata fields can be lost. They are carried forward only when the surviving node's value is empty.
- The patch is a no-op on an already-patched tree.
