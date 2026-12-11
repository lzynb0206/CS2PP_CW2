# Individual reflection — Ge Runqin

**Student ID: 33803846**

## i. Code summary

- Work undertaken: eight masks and four penalty rules.
- Modules: [masking.py](qr_app/core/masking.py), [masks.py](qr_app/gui/masks.py).
- Functions: `mask_pattern`, `apply_mask`, `score_matrix`, `best_mask`.
- Purpose: score candidates and support automatic/manual selection.
- Dependencies: NumPy, dataclasses; consumed by encoder and score display.
- Limitations: `best_mask` requires nonempty, valid score objects.

## ii. Design and exploration

I developed the eight mask patterns, the four penalty calculations and the score table. To compare masks fairly, I started each candidate from the same matrix. `apply_mask` copies the input and changes only unreserved cells. I scored each candidate with its own format bits in place, since those bits also affect the final pattern.

N3 required a different approach. A fixed string search misses patterns drawn at a larger scale. I compared the lengths of five runs in the ratio 1:1:3:1:1, then checked the light space on either side.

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

I learnt that a successful scan cannot tell me whether I selected the lowest penalty. On a small grid I can count every overlapping square by hand. Comparing all eight totals with an independent reference for the same input would also reveal ranking errors.

## Demonstration and verification

![Eight-mask comparison](evidence/screenshots/mask-scores.png)

This V2/Q example shows manual mask 0 scoring 1228 and lowest-scoring mask 7 at 1156, with all four components visible.

- [N1 and N2](tests/test_masking.py#L11) give 30 and 48 points for ten runs and sixteen overlapping squares on a solid 5×5 grid.
- [N3](tests/test_masking.py#L16) adds 40 points when the light gap reaches eight cells for a doubled pattern.
- [N4 and ties](tests/test_masking.py#L24) check the jump from 0 to 10 points at 56% dark and select mask 3 over 7 on a tie.

[GitLab CI](https://csgitlab.reading.ac.uk/cs2ppnu/group-06/cs2pp_cw/-/pipelines/9326) passed Ruff and all 20 tests.
