# Individual reflection — Wan Chen

**Student ID: 33804466**

## i. Code summary

- Work undertaken: persistent generation history and analytics.
- Modules: [history service](qr_app/services/history.py), [history GUI](qr_app/gui/history.py).
- Functions/class: `HistoryStore.record`, `HistoryStore.read`, `summarize`.
- Purpose: persist requests and display usage statistics.
- Dependencies: pandas, CSV files, file locking and the shared generation service.
- Limitations: unencrypted text, whole-file processing and potentially indefinite lock waiting.

## ii. Design and exploration

I developed the history store and the statistics view. I put the recording call in the shared generation service so both interfaces record each request once.

The user can select Auto and receive a V2 code, or enter unsupported text and receive no code at all. I stored the requested settings separately from the actual result. This lets the charts count a failure even when the encoder never selected an ECC level.

Two windows could read the same CSV before either saved its changes. Atomic replacement alone could let the second writer overwrite the first request. I held a lock across the whole read, append and replace operation.

## iii. Integration

The [generation service](qr_app/services/generation.py#L68) calls `history.record(...)` once per request. [HistoryDialog.refresh](qr_app/gui/history.py#L127) reads saved rows and calls `summarize`. Viewing history, editing input and decoding images add no generation records.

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

I learnt to define what a chart counts before plotting it. A failed request belongs in the daily total even when its ECC level is unknown. Preserving text exactly also means keeping sensitive input on disk. A clear-history button with confirmation would improve privacy. A lock timeout could explain why a save is delayed.

## Demonstration and verification

![Persisted requests](evidence/screenshots/history.png)

![Usage analytics](evidence/screenshots/statistics.png)

The screenshots show five successes, one failure, identifiers, settings and daily/ECC counts.

- [CSV round trip](tests/test_history.py#L19) preserves literal `NA`, line breaks and the requested setting alongside the resolved version.
- [Corrupt history](tests/test_history.py#L31) raises an error and leaves the original bytes intact.
- [Daily totals](tests/test_history.py#L38) separate requests across local midnight and count unresolved failures.

[GitLab CI](https://csgitlab.reading.ac.uk/cs2ppnu/group-06/cs2pp_cw/-/pipelines/9326) passed Ruff and all 20 tests.
