# Individual reflection — Fan Zhicheng

**Student ID: 33803792**

## i. Code summary

- Enhancement: V1/V2 and L/M/Q/H selection.
- Module: [specification.py](qr_app/core/specification.py).
- Functions/class: `select_specification`, `candidates`, `QRSpecification`.
- Purpose: select permitted specifications and expose capacity/block parameters.
- Collaboration: Lu Zhengyang contributed to selection and capacity implementation and integration with decoding.
- Dependencies: dataclasses; consumed by encoder, decoder and GUI.
- Limitations: versions above 2 and non-byte modes.

## ii. Design and exploration

I primarily developed specification parameters, capacity calculations and selection logic, with Lu Zhengyang contributing to parts of this development. Extending V1-L changed ECC allocation, alignment patterns and remainder bits as well as matrix size. Centralising parameters in an immutable object gave the modules a shared definition.

Exploring capacity exposed the twelve bits occupied by mode and length. Available data codewords therefore cannot all hold user text.

Automatic selection chooses the smallest fitting version and lowest fitting ECC; manual restrictions remain fixed. An 18-byte input selects V2-L automatically but fails under explicit V1-L settings. Our collaboration also connected these specifications to decoding.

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

I learned why matrix size alone cannot determine text capacity: functional patterns, error correction and headers also occupy space. Developing with Lu Zhengyang helped me consider how other modules use each parameter. Shared definitions made their relationships clearer.

I also learned to test exact capacity, one byte beyond it and manual restrictions separately. These cases explain correctness better than several short successful inputs. Clear rejection preserves the user's intended settings.

## Demonstration and verification

![Version and capacity display](evidence/screenshots/workbench.png)

The screenshot shows V2/Q, 13/20 bytes and a 25-by-25 symbol; [demo 5](evidence/demos/demo_5.txt) records the V1-L capacity error.

[Sample loading](tests/test_workbench.py#L39) preserves V2/Q; [demo regression](tests/test_history_and_demos.py#L45) removes obsolete images after failure.

[CI](.gitlab-ci.yml) defines lint/testing; local Ruff and five tests passed.
