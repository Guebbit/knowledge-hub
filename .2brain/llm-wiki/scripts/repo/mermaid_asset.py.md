---
source: scripts/repo/mermaid_asset.py
source_sha256: 251f39e2c58ac1687a83f464cf9ac27dac0e78852f60302c1bd63454da3b09aa
context_sha256: 362592dc0b876a67edc45f5f170baa1838ac115ec7ad9e95fe2f014f4529e2f0
generated_at: 2026-12-09T00:11:41.501597+00:00
model: claude-code:claude-sonnet-5-5
---

# scripts/repo/mermaid_asset.py

## Purpose
Keeps the Mermaid diagram library on disk so browser pages can draw diagrams offline. It downloads one pinned Mermaid version, checks it against a pinned SHA-384 hash, and caches it per user. It then copies it next to the generated map. Nothing here runs Mermaid. It is only fetched, verified, and placed for the browser to load later.

## Key elements
- `MERMAID_VERSION` (`"11.4.1"`): the pinned release. The docs say to bump it only together with a new hash, and to note the bump in `docs/graph-map.md`.
- `MERMAID_URL`: the jsDelivr CDN address of that exact version.
- `MERMAID_SRI`: the expected `sha384-<base64>` hash. It is also the browser's integrity value for the online fallback.
- `LOCAL_MERMAID`: the repo-relative path `<MAP_DIR>/mermaid.min.js` (`MAP_DIR` comes from the shared config), which the pages load first.
- `_sri(data)`: computes the integrity string for some bytes.
- `cached_path(cache_root)`: returns `cache_root/mermaid-<version>/mermaid.min.js`. Each version gets its own folder, so a bump never reuses an old file.
- `_verified(path)`: returns the file's bytes if it exists and matches the pinned hash, otherwise `None`.
- `fetch_mermaid(cache_root)`: returns the cached path if it is already valid. Otherwise it downloads over HTTPS with a 60-second timeout and checks the hash. It writes the file only when the hash matches, and raises `UserError` on a mismatch.
- `install_mermaid(cache_root, repo)`: calls `fetch_mermaid`, then copies the verified file to `repo/LOCAL_MERMAID`, creating folders as needed.

## Relationships
- `scripts/shared/utils.py`: provides `UserError`, raised when the download's hash is wrong.
- `scripts/repo/html_view.py`: a listed neighbor. This file does not import it, and the content shows no direct interaction. The pages that load the local Mermaid copy first (with an online fallback using the SRI value) are presumably the HTML views.

## Notes
- The file is fetched at run time into the per-user cache and is never vendored into git. The output location is already gitignored.
- A cached file with a bad hash is silently replaced on the next fetch. A bad download is never written to disk.
- Installation always overwrites the destination file with the verified bytes.
- `fetch_mermaid` prints `Mermaid  : fetching <version> (pinned)` before it downloads.
- The download uses `urllib.request.urlopen` on a fixed HTTPS URL, marked `# noqa: S310`.
