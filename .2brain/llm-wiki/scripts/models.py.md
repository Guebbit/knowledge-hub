---
source: scripts/models.py
source_sha256: 291ae65f03401bbb37dab72067700163f57c7690ecfd0d4d79cd15b02ec28733
context_sha256: 4ff826c4d09041a345b947bb04dd6d3daf17acc8dde34ff601330a2423e79c75
generated_at: 2026-12-09T00:06:00.190414+00:00
model: claude-code:claude-sonnet-5-5
---

# scripts/models.py

## Purpose
Command-line manager for non-Ollama models. It currently supports only Whisper models (via `faster-whisper`). It can download, list, and delete them. Models are stored under `MODELS_PATH/whisper/`, which is bind-mounted from `./models` on the host.

## Key elements
- `WHISPER_SIZES`: the valid sizes: `tiny`, `base`, `small`, `medium`, `large-v2`, `large-v3`.
- `cmd_pull(target)`: parses `whisper/<size>` and validates the type and size. It imports `faster_whisper` lazily and creates the whisper directory if needed. It then calls `WhisperModel(size, device="cpu", download_root=...)`, which fetches the weights if they aren't cached.
- `cmd_list()`: iterates the subdirectories of `MODELS_PATH/whisper` and prints each as `whisper/<name>` with its recursive size in MB. If nothing is found, it prints "No models downloaded yet."
- `cmd_delete(target)`: validates `whisper/<size>`, errors if the directory doesn't exist, and otherwise removes it with `shutil.rmtree`.
- `_usage()`: prints the module docstring and exits with status 1.
- `__main__` block: dispatches `pull`, `list`, and `delete` from `sys.argv`. `pull` and `delete` require a second argument.

Usage:
```
python models.py pull whisper/<size>
python models.py list
python models.py delete whisper/<size>
```

## Relationships
- `scripts/shared/config.py`: provides `MODELS_PATH`, the root directory for all model storage.
- `scripts/shared/utils.py`: provides `die`, which every validation and error path uses to report errors and abort.

## Notes
- `faster_whisper` is imported inside `cmd_pull`, so `list` and `delete` work without it installed. If it is missing, `pull` calls `die` with an install hint.
- The download uses `device="cpu"`, since no GPU is needed to fetch the files.
- `cmd_delete` and `cmd_list` work from directory names, not from validated sizes. `cmd_delete` does not check `size` against `WHISPER_SIZES`. It only checks that the directory exists.
- `cmd_delete` does not ask for confirmation.
- The `from shared...` imports assume the script is run with `scripts/` as the working or import root.
