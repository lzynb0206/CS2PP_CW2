# Individual reflection — Ge Runqin

**Student ID: 33803846**

## i. Code summary

- Enhancement: eight masks and four penalty rules.
- Modules: [masking.py](qr_app/core/masking.py), [masks.py](qr_app/gui/masks.py).
- Key functions: `mask_pattern`, `apply_mask`, `score_matrix`, `best_mask`.
- Purpose: select the lowest-penalty mask or preserve a manual choice.
- Dependencies: NumPy, dataclasses; used by encoder and score display.
- Limitations: `best_mask` requires nonempty, valid score objects.

## ii. Design and exploration

Moving beyond a fixed mask required eight candidate matrices. Exploring scoring order showed that each candidate must receive its own format information before evaluation; otherwise the scored matrix differs from the final symbol.

`apply_mask` copies the input and changes only unreserved cells. This preserves functional patterns and prevents one candidate from changing another. N3 required particular attention to run ratios and exterior light space: a fixed substring search would not express the implemented rule.

I worked with Lu Zhengyang to check the four penalties, automatic minimum selection and manual selection. The score table exposes this distinction: manual mode can intentionally retain a higher-scoring mask. Successful decoding therefore cannot establish correct penalty calculations.

## iii. Integration

[generate_qr](qr_app/core/encoder.py#L248) constructs candidates, calls `score_matrix`, then `best_mask`. Returned scores feed the GUI, while the selected mask enters history. Reusing the encoder's scores avoids a separate GUI calculation that could disagree.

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

The tuple key expresses both ordering rules together, avoiding separate mutable variables for minimum tracking and tie handling.

## vi. Challenges and lessons

The main challenge was keeping candidate construction, scoring and final output consistent while protecting reserved cells. I learned to separate masking formulas, fixed-pattern preservation, individual penalties and selection policy during validation.

Small cases with known expected scores and independent references are especially valuable for N3 boundaries and N4 thresholds. A correct manual-mask round trip checks agreement between masking and format information, but cannot replace those targeted checks or establish optimal selection.

## Demonstration and verification

![Eight-mask comparison](evidence/screenshots/mask-scores.png)

For this V2/Q example, manual mask 0 scores 1228; mask 7 is lowest at 1156. All four components remain visible.

[Sample loading](tests/test_workbench.py#L39) checks mask 5 and recovered text, providing integration coverage.

[CI](.gitlab-ci.yml) defines lint and test jobs; local Ruff and all five tests passed.
