# Individual reflection — Wan Chen

**Student ID: 33804466**

## i. Code summary

- Enhancement: persistent generation history and analytics.
- Modules, attributed in README: [history service](qr_app/services/history.py), [history GUI](qr_app/gui/history.py).
- Key functions/class: `HistoryStore.record`, `HistoryStore.read`, `summarize`.
- Purpose: record requests and display usage statistics.
- Dependencies: pandas, CSV files, file locking; called by the shared generation service.
- Limitations: unencrypted text, whole-file processing and potentially indefinite lock waiting.

## ii. Design and exploration

History was introduced in `481810d` on 12 November. Recording only successes would hide rejected inputs, so the service records both outcomes and retains requested settings even when resolution fails. Viewing history and decoding images do not create generation requests.

Commit `ec54495` on 7 December documents a later problem: nonblocking locks could reject a second overlapping writer. The revision waits for the lock before reading, appending and replacing the CSV. This demonstrates why correct single-window output did not establish safe concurrent operation. Atomic replacement protects the file, while locking protects the complete read-modify-write transaction.

## iii. Integration

[generate](qr_app/services/generation.py#L67) calls `history.record(...)` once per request. `HistoryDialog.refresh()` reads persisted rows and calls `summarize`, so charts describe stored outcomes rather than temporary interface state.

## iv. Key-function example

```python
from pathlib import Path
from qr_app.services.history import HistoryStore, summarize

summary = summarize(HistoryStore(Path("data/generation_history.csv")).read())
print(summary.total, summary.succeeded, summary.failed)
```

Given a validated history table, `summarize` returns request totals, ECC frequencies and daily success/failure counts without changing the file.

## v. Idiomatic Python

From [summarize](qr_app/services/history.py#L142):

```python
ecc_counts = frame.groupby("ecc_level").size().reindex(["L", "M", "Q", "H"], fill_value=0)
```

The labelled pandas pipeline states aggregation and missing-category handling directly, avoiding manual row loops and separate counter initialisation.

## vi. Challenges and revision

Preserving exact text and distinguishing requested from resolved settings complicates logging. If revising this enhancement, I would add bounded lock waiting, reduce whole-file rewrites, and test the Windows lock branch on a lab computer. Clear deletion controls would improve privacy.

## Demonstration and verification

![Persisted request details](evidence/screenshots/history.png)

![Usage analytics](evidence/screenshots/statistics.png)

The examples show five successes and one failure, including identifiers, settings and daily/ECC counts.

[Sample loading](tests/test_workbench.py#L39) checks one record; [input editing](tests/test_workbench.py#L60) adds none; [concurrent writers](tests/test_history_and_demos.py#L21) preserves all requests and unique IDs.

[CI configuration](.gitlab-ci.yml) defines lint and unit-test jobs. Local checks passed Ruff and all five tests.
