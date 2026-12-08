# Individual reflection — Wan Chen

**Student ID: 33804466**

## i. Code summary

- Enhancement: persistent generation history and analytics.
- Modules: [history service](qr_app/services/history.py), [history GUI](qr_app/gui/history.py).
- Key functions/class: `HistoryStore.record`, `HistoryStore.read`, `summarize`.
- Purpose: record requests and display usage statistics.
- Dependencies: pandas, CSV files, file locking; called by the shared generation service.
- Limitations: unencrypted text, whole-file processing and potentially indefinite lock waiting.

## ii. Design and exploration

I connected CLI and GUI requests to the same generation service so equivalent inputs/settings follow one path and each request creates one history entry. Recording only successes would hide rejected inputs; failures therefore retain requested settings even when resolution cannot finish. Viewing history, editing input and decoding images do not create generation requests.

Exploring overlapping writes exposed a problem: a nonblocking lock could reject the second writer. Waiting before reading, appending and replacing the CSV preserves both requests. Atomic replacement protects the file; locking protects the complete read-modify-write operation. Single-window success alone could not demonstrate this behaviour.

## iii. Integration

[generate](qr_app/services/generation.py#L67) calls `history.record(...)` once per request. [HistoryDialog.refresh](qr_app/gui/history.py#L127) reads persisted rows and calls `summarize`, so charts describe stored outcomes. Integration checks cover CLI/GUI consistency and one record per request.

## iv. Key-function example

```python
from pathlib import Path
from qr_app.services.history import HistoryStore, summarize

summary = summarize(HistoryStore(Path("data/generation_history.csv")).read())
print(summary.total, summary.succeeded, summary.failed)
```

Given a validated history table, `summarize` returns totals, ECC frequencies and daily success/failure counts without changing the file.

## v. Idiomatic Python

From [summarize](qr_app/services/history.py#L142):

```python
ecc_counts = frame.groupby("ecc_level").size().reindex(["L", "M", "Q", "H"], fill_value=0)
```

The labelled pandas pipeline expresses aggregation and missing-category handling directly, replacing manual row loops and separate counter initialisation.

## vi. Challenges and lessons

Reliable logging depends on defining a request, preserving exact text and distinguishing requested from resolved settings. Concurrency adds a separate correctness requirement: every accepted request must survive overlapping writes.

These problems taught me to check the complete persistence operation and derive analytics from saved data. Bounded waiting, Windows lock verification and reduced whole-file rewriting are concrete improvement priorities. Because raw inputs remain unencrypted, clear deletion controls also matter for privacy.

## Demonstration and verification

![Persisted request details](evidence/screenshots/history.png)

![Usage analytics](evidence/screenshots/statistics.png)

The examples show five successes and one failure, identifiers, settings and daily/ECC counts.

[Sample loading](tests/test_workbench.py#L39) creates one entry; [input editing](tests/test_workbench.py#L60) adds none; [concurrent writers](tests/test_history_and_demos.py#L21) preserves requests and unique IDs.

[CI](.gitlab-ci.yml) defines lint and test jobs; local Ruff and all five tests passed.
