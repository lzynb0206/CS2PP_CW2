# Individual reflection — Fan Zhicheng

**Student ID: 33803792**

## i. Code summary

- Work undertaken: V1/V2 and L/M/Q/H selection.
- Module: [specification.py](qr_app/core/specification.py).
- Functions/class: `select_specification`, `candidates`, `QRSpecification`.
- Purpose: select permitted specifications and expose capacity/block parameters.
- Dependencies: dataclasses; consumed by encoder, decoder and GUI.
- Limitations: versions above 2 and non-byte modes.

## ii. Design and exploration

I developed the version and error correction selection logic. Moving from V1 to V2 changed the alignment pattern, remainder bits and codeword allocation. I kept these parameters together in an immutable `QRSpecification` so the encoder and capacity display could use the same values.

V1-L offers 19 data codewords, but the mode and length fields take 12 bits. That leaves room for 17 whole bytes of text. I used this boundary to separate automatic selection from manual restrictions. At 18 bytes the automatic setting selects V2-L, while an explicit V1-L request reports a capacity error.

## iii. Integration

[generate_qr](qr_app/core/encoder.py#L179) counts encoded bytes and calls `select_specification`; its result controls codewords and matrix size. [GUI feedback](qr_app/gui/controller.py#L56) and decoding use the same definitions, reducing inconsistent limits and duplicated parameters.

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

The computed property provides natural attribute access while deriving capacity from allocation, avoiding a separately stored value that could disagree.

## vi. Lessons

I learnt that a short message can hide a capacity error. Testing the exact limit and one byte over showed whether I had allowed for the header.

A more useful error message could suggest the smallest version that fits while keeping the user's chosen ECC level, or explain when neither version fits.

## Demonstration and verification

![Version and capacity display](evidence/screenshots/workbench.png)

The screenshot shows V2/Q, 13/20 bytes and a 25-by-25 symbol; [demo 5](evidence/demos/demo_5.txt) records the V1-L capacity error.

- [Capacity](tests/test_specification.py#L9) accepts each of the eight published limits and rejects one extra byte.
- [Automatic selection](tests/test_specification.py#L20) switches versions at 18 bytes and rejects 33 bytes.
- [Fixed settings](tests/test_specification.py#L28) preserve Q or V1 even when the input would fit under another setting.

[GitLab CI](https://csgitlab.reading.ac.uk/cs2ppnu/group-06/cs2pp_cw/-/pipelines/9326) passed Ruff and all 20 tests.
