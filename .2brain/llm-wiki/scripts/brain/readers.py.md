---
source: scripts/brain/readers.py
source_sha256: 191012bad562144f580b0168953fbda77ab69492ebedfed245c2c5b06a004513
context_sha256: 6ed6d2a656c0c4fd75e5e340168e1cd0eb8b716422aa2ec978613b8192a67a23
generated_at: 2026-12-09T00:05:35.202930+00:00
model: claude-code:claude-sonnet-5-5
---

# scripts/brain/readers.py

## Purpose
Converts files of different formats into plain-text strings. Its only public entry point is `read_source(path)`. Callers get text back whatever the file type. Format-specific logic sits in private readers selected through a dispatch table, so supporting a new type never requires changing `read_source()`.

## Key elements
- `read_source(path: Path) -> str`: looks up `path.suffix.lower()` in `_READERS`. It falls back to `_read_text` for unlisted extensions, including `.md` and `.txt`.
- `_read_text`: calls `path.read_text(errors="replace")`, so undecodable bytes are replaced and don't raise.
- `_read_audio`: transcribes audio/video with `faster_whisper.WhisperModel`.
  - The model size comes from the `WHISPER_MODEL` env var and defaults to `"base"`.
  - Weights are cached in `MODELS_PATH / "whisper"`, which is created if missing.
  - It uses `device="auto"` and `compute_type="auto"`.
  - It prints a progress line, then joins the stripped segment texts with spaces.
- `_read_pdf`: uses `pypdf.PdfReader` and joins each page's text with newlines. Pages with no extractable text (`None`) become empty strings.
- `_read_html`: strips tags with BeautifulSoup (`html.parser`). If `bs4` isn't installed, it falls back to a regex that replaces `<...>` with a space.
- `_READERS`: the dispatch dict mapping extension to reader. It expands every extension in `AUDIO_EXTENSIONS` to `_read_audio`, then adds `.pdf` and `.html`.

## Relationships
- `scripts/shared/config.py`: supplies `AUDIO_EXTENSIONS`, which determines which extensions route to `_read_audio`, and `MODELS_PATH`, the base directory for the Whisper model cache.
- `scripts/shared/utils.py`: supplies `UserError`, raised when `faster-whisper` or `pypdf` is missing.
- `scripts/main.py` is listed as a graph neighbor. This file's content shows no direct interaction with it. Any use would be through `read_source()`.

## Notes
- To add a format, write a `_read_X(path)` function and add one entry to `_READERS`. `_READERS` is defined at the bottom of the file, after the functions, so the names are already in scope.
- `faster_whisper`, `pypdf`, and `bs4` are imported lazily inside the readers. Missing `faster_whisper` or `pypdf` fails only when such a file is read, with a `UserError` that includes the pip install command.
- Missing `bs4` does not raise. The HTML reader silently degrades to the regex fallback, which is cruder than BeautifulSoup: it does no entity decoding and does not drop `<script>`/`<style>` content.
- Audio transcription downloads and caches model weights on first use, and it can be slow.
