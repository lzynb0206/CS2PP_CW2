# Individual reflection — Ge Runqin

**Student ID: 33803846**

## i. Code summary

- Enhancement: eight masks and four penalty rules.
- Modules, attributed in README: [masking.py](qr_app/core/masking.py), [masks.py](qr_app/gui/masks.py).
- Key functions: `mask_pattern`, `apply_mask`, `score_matrix`, `best_mask`.
- Purpose: select the lowest-penalty mask or preserve a manual choice.
- Dependencies: NumPy, dataclasses; consumed by encoder and score display.
- Limitations: `best_mask` requires nonempty, valid score objects.

## ii. Design and exploration

Commit `52b0318` on 12 November replaced the fixed-mask-only workflow with eight candidates. Each candidate receives its own format information before scoring. Otherwise the scored matrix would differ from the displayed symbol.

The difficult distinction is between changing data cells and preserving functional patterns. `apply_mask` copies the matrix and excludes reserved cells. N3 additionally uses run ratios and exterior light space; treating it as a simple fixed substring would miss the implemented scoring convention.

The score table makes the tradeoff observable: automatic mode minimises the total, while manual mode deliberately preserves a potentially worse choice. Correct decoding is therefore necessary but does not prove penalty calculations are correct.

## iii. Integration

[generate_qr](qr_app/core/encoder.py#L248) constructs candidates, calls `score_matrix`, then `best_mask`. Its result carries component scores to the GUI and history, avoiding a second independent GUI calculation.

## iv. Key-function example

```python
from qr_app.core.encoder import generate_qr
from qr_app.core.masking import best_mask

qr = generate_qr("known", version=1, ecc_level="L")
print(best_mask(qr.mask_scores))  # 7
```

Given candidate scores, `best_mask` returns the minimum-total mask number, breaking ties by the lower number.

## v. Idiomatic Python

From [best_mask](qr_app/core/masking.py#L102):

```python
return min(scores, key=lambda score: (score.total, score.mask)).mask
```

The tuple key expresses both ordering rules in one place, avoiding separate mutable minimum and tie-tracking variables.

## vi. Challenges and revision

Reference fixtures were removed in cleanup `144abfa`. If revising this enhancement, I would restore independent score fixtures and targeted N1-N4 boundary tests, especially N3 borders and N4 thresholds. A successful manual-mask round trip cannot detect every scoring error.

## Demonstration and verification

![Eight-mask comparison](evidence/screenshots/mask-scores.png)

For the pictured V2/Q example, manual mask 0 scores 1228; mask 7 is lowest at 1156. All four components remain visible.

[Sample loading](tests/test_workbench.py#L39) verifies mask 5 and recovered text, testing agreement between format bits and masking.

[CI configuration](.gitlab-ci.yml) defines lint and unit-test jobs. Local checks passed Ruff and all five tests.
