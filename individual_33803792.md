# Individual reflection — Fan Zhicheng

**Student ID: 33803792**

## i. Code summary

- Enhancement: V1/V2 and L/M/Q/H selection.
- Module, attributed in README: [specification.py](qr_app/core/specification.py).
- Key functions/class: `select_specification`, `candidates`, `QRSpecification`.
- Purpose: select a permitted specification and report capacity.
- Dependencies: standard-library dataclasses; used by encoder, decoder and GUI capacity display.
- Limitations: Versions above 2 and non-byte encoding modes.

## ii. Design and exploration

Commit `5046c8d` on 15 November expanded the earlier V1-L implementation. A larger matrix alone was insufficient: data capacity, ECC counts, alignment patterns and remainder bits also changed. Centralising these parameters in an immutable specification gives encoding, rendering and decoding a consistent contract.

A key distinction is byte capacity versus data-codeword count: mode and length consume twelve bits. Automatic selection preserves the brief's lowest-fitting-ECC policy; manual choices remain fixed. Consequently 18 bytes select V2-L automatically, but must fail if the user explicitly selects V1-L. This makes failure informative rather than silently overriding the user's settings.

## iii. Integration

[generate_qr](qr_app/core/encoder.py#L176) counts encoded bytes and calls `select_specification`; the returned object controls codewords and matrix size. [GUI capacity feedback](qr_app/gui/controller.py#L56) uses the same specification before generation.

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

A computed property exposes capacity clearly while keeping it derived from the actual codeword allocation, avoiding a second stored value that could disagree.

## vi. Challenges and revision

Changing the specification affects both interfaces and decoding. If revising this enhancement, I would preserve parameterised boundary tests for every version/ECC pair, explicit-choice rejection and automatic transitions, rather than validate only a short successful input.

## Demonstration and verification

![Version and capacity display](evidence/screenshots/workbench.png)

The screenshot shows V2/Q, 13/20 bytes and a 25-by-25 symbol. [Demo 5](evidence/demos/demo_5.txt) retains the V1-L capacity failure.

[Sample loading](tests/test_workbench.py#L39) preserves V2/Q in the decoded export; [demo regression](tests/test_history_and_demos.py#L45) removes obsolete success images after a capacity failure.

[CI configuration](.gitlab-ci.yml) defines lint and unit-test jobs. Local checks passed Ruff and all five tests.
