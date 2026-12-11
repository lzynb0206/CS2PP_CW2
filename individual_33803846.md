# Individual reflection — Ge Runqin

**Student ID: 33803846**

## i. Code summary

- Enhancement: eight masks and four penalty rules.
- Modules: [masking.py](qr_app/core/masking.py), [masks.py](qr_app/gui/masks.py).
- Functions: `mask_pattern`, `apply_mask`, `score_matrix`, `best_mask`.
- Purpose: score candidates and support automatic/manual selection.
- Collaboration: Lu Zhengyang contributed to mask/penalty implementation and integration with generation and decoding.
- Dependencies: NumPy, dataclasses; consumed by encoder and score display.
- Limitations: `best_mask` requires nonempty, valid score objects.

## ii. Design and exploration

I primarily developed masking, scoring and their display, with Lu Zhengyang contributing to parts of the rules. Creating eight candidates required starting each from the same matrix. `apply_mask` therefore copies input and changes only unreserved cells, protecting fixed patterns and preventing candidates from affecting one another.

Each candidate needs its own format information before scoring, so the evaluated matrix matches final output. N3 required attention to run ratios and adjacent light space; a fixed substring search would not express the implemented rule. Our joint development also connected mask selection with format recovery during decoding.

## iii. Integration

[generate_qr](qr_app/core/encoder.py#L248) constructs candidates, calls `score_matrix`, then `best_mask`. Returned scores feed the GUI; selected settings enter history. Automatic mode uses the minimum, while manual mode preserves the chosen mask and displays its score.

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

The tuple key expresses both ordering rules, avoiding separate mutable variables for minimum tracking and tie handling.

## vi. Lessons

I learned to separate candidate construction, fixed-pattern protection, individual penalties and selection policy. Developing and integrating with Lu Zhengyang made the distinction between decodability and scoring clearer: recovering the text does not establish minimum-penalty selection.

Array operations and tuple ordering helped me express rules directly. Small cases with known expected results are especially useful for N3 boundaries and N4 thresholds; independent references provide evidence that internal round trips cannot.

## Demonstration and verification

![Eight-mask comparison](evidence/screenshots/mask-scores.png)

This V2/Q example shows manual mask 0 scoring 1228 and lowest-scoring mask 7 at 1156, with all four components visible.

[Sample loading](tests/test_workbench.py#L39) checks mask 5 and recovered text, providing integration evidence rather than independent penalty verification.

[CI](.gitlab-ci.yml) defines lint/testing; local Ruff and five tests passed.
