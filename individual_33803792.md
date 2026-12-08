# Individual reflection — Fan Zhicheng

**Student ID: 33803792**

## i. Code summary

- Enhancement: V1/V2 and L/M/Q/H selection.
- Module: [specification.py](qr_app/core/specification.py).
- Key functions/class: `select_specification`, `candidates`, `QRSpecification`.
- Purpose: select a permitted specification and report capacity.
- Dependencies: standard-library dataclasses; used by encoder, decoder and GUI capacity display.
- Limitations: versions above 2 and non-byte encoding modes.

## ii. Design and exploration

Expanding V1-L required more than enlarging the matrix: capacity, ECC allocation, alignment patterns and remainder bits also changed. I centralised parameters in an immutable specification and worked with Lu Zhengyang on capacity boundaries and consistency with decoding.

Exploring capacity calculations exposed the difference between data codewords and usable payload: mode and length consume twelve bits. Deriving capacity from this allocation prevents the interface from accepting text that the encoder cannot store.

Automatic selection chooses the smallest fitting version and lowest fitting ECC. Manual choices remain fixed. Thus 18 bytes select V2-L automatically, but fail under an explicit V1-L restriction. A clear capacity error preserves the meaning of the user's choice.

## iii. Integration

[generate_qr](qr_app/core/encoder.py#L176) counts encoded bytes and calls `select_specification`; the result controls codewords and matrix size. [GUI capacity feedback](qr_app/gui/controller.py#L56) uses the same specification before generation, keeping displayed limits consistent with encoding.

## iv. Key-function example

```python
from qr_app.core.specification import select_specification

spec = select_specification(18)
print(spec.version, spec.ecc_level, spec.capacity)  # 2 L 32
```

Given a byte count and optional restrictions, `select_specification` returns the first fitting permitted specification or raises `QRInputError`.

## v. Idiomatic Python

From [QRSpecification](qr_app/core/specification.py#L38):

```python
@property
def capacity(self):
    return (self.data_codewords * 8 - 12) // 8
```

The computed property gives natural attribute access while deriving capacity from codeword allocation, avoiding a separately stored value that could disagree.

## vi. Challenges and lessons

A specification change affects generation, feedback and decoding together. Agreeing shared parameters with Lu Zhengyang clarified these dependencies and reduced repeated calculations.

This taught me to distinguish automatic selection from explicit restrictions and to validate boundaries systematically. Each version/ECC pair needs checks at capacity and one byte beyond it, alongside automatic transitions and rejected manual settings. Short successful inputs alone cannot establish correct capacity handling.

## Demonstration and verification

![Version and capacity display](evidence/screenshots/workbench.png)

The screenshot shows V2/Q, 13/20 bytes and a 25-by-25 symbol. [Demo 5](evidence/demos/demo_5.txt) shows the V1-L capacity error.

[Sample loading](tests/test_workbench.py#L39) preserves V2/Q; [demo regression](tests/test_history_and_demos.py#L45) removes obsolete images after failure.

[CI](.gitlab-ci.yml) defines lint and test jobs; local Ruff and all five tests passed.
