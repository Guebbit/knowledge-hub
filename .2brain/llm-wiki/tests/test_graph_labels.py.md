---
source: tests/test_graph_labels.py
generated_at: 2026-12-09T00:17:08.995146+00:00
model: claude-code:claude-sonnet-5-5
---

# tests/test_graph_labels.py

## Purpose
Tests for `repo.graph_labels`, which copies graphify's sidecar community names onto `graph.json` nodes. The fixture mirrors a real `graphify update` run. Code nodes have a community id but no name. One concept node has a stale, wrong name hint. The sidecar names every community.

## Key elements
- `_graph()`: builds the fixture graph.
  - Communities 0 and 1 are unnamed code nodes (`a`, `b`, `c`).
  - Node `k` is in community 2 and has the stale name "Project Config & Docs".
  - Node `x` has no community.
  - There is one link, `a`→`b`.
- `_LABELS`: sidecar contents mapping `"0"`, `"1"` and `"2"` to names.
- `_write(tmp_path, graph, labels)`: writes `graph.json` and the sidecar (`LABELS_FILENAME`) into a temp directory. Passing `None` skips a file. A string `labels` value is written raw, so tests can produce corrupt JSON.
- Tests for `read_labels`:
  - Integer-string keys are parsed to ints.
  - Entries with a bad key, a non-string value or an empty name are dropped.
  - The result is `None` when the file is missing, is corrupt JSON, or is not a JSON object.
- `community_ids` test: ignores non-integer ids (including `True` and `"4"`), missing ids and non-dict nodes. The expected result is `{0, 3}`.
- `labels_cover` test: true only if every needed id has a label. Extra labels are fine, and an empty set is covered.
- `with_community_names` tests:
  - Every node with a community gets the sidecar name, overriding the stale hint.
  - Nodes without a community are left unnamed.
  - The returned renamed count is 4.
  - Links are preserved.
  - The input graph is not mutated.
- `stamp_community_names` tests, which check the returned `Stamp(StampOutcome, count)`:
  - `STAMPED` with a count of 4, and the names are written into `graph.json`. No `graph.json.tmp` is left behind.
  - A second run returns `ALREADY_CURRENT` and leaves the file byte-identical.
  - `INCOMPLETE_LABELS` when the sidecar misses a community. The graph file is left untouched.
  - `NO_LABELS` when the sidecar is missing.
  - `NO_GRAPH` when `graph.json` is missing.

## Relationships
- It imports and exercises `LABELS_FILENAME`, `Stamp`, `StampOutcome`, `community_ids`, `labels_cover`, `read_labels`, `stamp_community_names` and `with_community_names` from `scripts/repo/graph_labels.py`. That module is imported as `repo.graph_labels`.
- Everything else comes from `json`, `pathlib` and pytest's `tmp_path`.

## Notes
- Stamping must be all-or-nothing. A sidecar that doesn't cover every community id in the graph leaves `graph.json` unchanged.
- The tests expect the write to go through a temporary `graph.json.tmp` file that doesn't remain afterwards.
- `bool` values are not accepted as community ids, even though `True` is an `int` in Python.
