# Individual reflection — Wan Chen

**Student ID: 33804466**

## i. Code summary

- Enhancement: persistent generation history and analytics.
- Modules: [history service](qr_app/services/history.py), [history GUI](qr_app/gui/history.py).
- Functions/class: `HistoryStore.record`, `HistoryStore.read`, `summarize`.
- Purpose: persist requests and display usage statistics.
- Collaboration: Lu Zhengyang participated in integration connecting generation parameters, results and history.
- Dependencies: pandas, CSV files, file locking and the shared generation service.
- Limitations: unencrypted text, whole-file processing and potentially indefinite lock waiting.

## ii. Design and exploration

I primarily developed shared generation, history and analytics, collaborating with Lu Zhengyang on integration. Connecting CLI and GUI to one service gives equivalent inputs/settings the same processing path and records each request once.

Requested settings can differ from resolved parameters under automatic selection; failures may never resolve them. Records therefore preserve requests, outcomes and errors without inventing successful results.

Exploring overlapping writes showed that nonblocking locking could reject a second writer. Holding a lock throughout reading, appending and replacing the CSV protects the complete operation. Atomic replacement protects the file write; locking protects the read-modify-write sequence.

## iii. Integration

The [generation service](qr_app/services/generation.py#L68) calls `history.record(...)` once per request. [HistoryDialog.refresh](qr_app/gui/history.py#L127) reads saved rows and calls `summarize`. Viewing history, editing input and decoding images add no generation records. Integration with Lu Zhengyang connected requested settings to actual saved outcomes.

## iv. Key-function example

```python
from pathlib import Path
from qr_app.services.history import HistoryStore, summarize

summary = summarize(HistoryStore(Path("data/generation_history.csv")).read())
print(summary.total, summary.succeeded, summary.failed)
```

Given a validated table, `summarize` returns totals, ECC frequencies and daily success/failure counts without modifying the file.

## v. Idiomatic Python

From [summarize](qr_app/services/history.py#L142):

```python
ecc_counts = frame.groupby("ecc_level").size().reindex(["L", "M", "Q", "H"], fill_value=0)
```

The pandas pipeline expresses grouped counting and missing-category handling directly, avoiding manual row loops and separate counters.

## vi. Lessons

I learned to define a request before counting it: generation, editing and viewing are different actions. Integration with Lu Zhengyang showed why statistics must reflect persisted data and distinguish requested settings from actual results.

Concurrency taught me that successful individual writes do not prove overlapping operations are safe. Locks and atomic replacement protect different stages. Preserving raw text also made me consider retention, deletion and privacy; bounded waiting and platform-specific checks remain useful improvements.

## Demonstration and verification

![Persisted requests](evidence/screenshots/history.png)

![Usage analytics](evidence/screenshots/statistics.png)

The screenshots show five successes, one failure, identifiers, settings and daily/ECC counts.

[Sample loading](tests/test_workbench.py#L39) adds one entry; [editing](tests/test_workbench.py#L60) adds none; [concurrent writers](tests/test_history_and_demos.py#L21) preserves requests and unique IDs.

[CI](.gitlab-ci.yml) defines lint/testing; local Ruff and five tests passed.
