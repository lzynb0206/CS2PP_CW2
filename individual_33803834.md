# Individual reflection — Lu Zhengyang

**Student ID: 33803834**

## i. Code summary

- Work undertaken: led image detection/decoding; jointly developed version/ECC selection, codeword recovery, eight masks and four penalty rules.
- Main modules: [detection.py](qr_app/core/detection.py), [decoder.py](qr_app/core/decoder.py).
- Joint-development modules: [specification.py](qr_app/core/specification.py), [codewords.py](qr_app/core/codewords.py), [masking.py](qr_app/core/masking.py).
- Detection/decoding functions: `find_finders`, `decode_pixels`, `read_format`, `decode_matrix`, `parse_payload`.
- Related shared functions: `select_specification`, `recover_blocks`, `mask_pattern`, `apply_mask`, `score_matrix`, `best_mask`.
- Purpose: recover text and keep generation/decoding rules consistent.
- Dependencies: NumPy, reedsolo, shared geometry/specifications and `services.decoding`.
- Limitations: V1/V2 Latin-1 byte mode; unsupported perspective, arbitrary rotations, mirrored images and damaged fixed patterns.

## ii. Design and exploration

I directly participated in developing multiple modules while coordinating responsibilities, dependencies, milestones and integration as group leader.

I separated decoding into image loading, grid detection, format recovery, unmasking, correction and payload parsing. Diagnostics identify failing stages; comparing format copies rejects contradictory parameters.

With Fan Zhicheng, I contributed to specification selection and capacity handling; with Ge Runqin, to mask and penalty implementation. Codeword recovery connected these rules to decoding. I also collaborated with Wan Chen and Wang Yuheng on integration with history and process displays.

## iii. Integration

GUI and CLI call [decode_file(path)](qr_app/services/decoding.py#L65), which loads pixels and invokes `decode_pixels`. Shared specifications, layouts and masks connect decoding to generation; importing images creates no generation-history entry.

## iv. Key-function example

```python
from pathlib import Path
from qr_app.services.decoding import load_pixels
from qr_app.core.detection import decode_pixels

gray, _ = load_pixels(Path("evidence/demos/demo_1.png"))
result = decode_pixels(gray)
print(result.text)  # known
```

Given supported grayscale pixels, `decode_pixels` returns text and metadata or raises a descriptive decoding error.

## v. Idiomatic Python

From [read_format](qr_app/core/decoder.py#L44):

```python
candidates = [(level, mask) for level in "LMQH" for mask in range(8)
              if (value ^ format_bits(level, mask)).bit_count() <= 3]
```

The comprehension combines generation and filtering; `bit_count()` avoids manual counting.

## vi. Lessons

I learned how localisation, format recovery and correction solve different problems. Joint development showed how one parameter affects capacity, layout and interfaces. Clear shared definitions simplify integration, but shared mistakes can survive round trips. This taught me to distinguish consistency checks from independent validation and to examine malformed inputs and correction boundaries. Leadership also required understanding teammates' interfaces and resolving concrete dependencies together.

## Demonstration and verification

![Decoded V2-Q image](evidence/screenshots/decoding.png)

The screenshot recovers `QR coursework`: V2/Q, mask 0, 13 bytes, zero corrected codewords.

[Export/decode](tests/test_workbench.py#L39) checks text and settings; [input editing](tests/test_workbench.py#L60) prevents stale exports.

[CI](.gitlab-ci.yml) defines lint/testing; local Ruff and five tests passed.
