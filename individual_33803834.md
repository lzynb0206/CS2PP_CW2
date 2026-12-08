# Individual reflection — Lu Zhengyang

**Student ID: 33803834**

## i. Code summary

- Enhancement: QR image detection and decoding.
- Modules: [detection.py](qr_app/core/detection.py), [decoder.py](qr_app/core/decoder.py).
- Key functions: `decode_pixels`, `decode_matrix`, `read_format`.
- Purpose: recover text and diagnostics from supported images.
- Dependencies: NumPy, shared geometry/masks/specifications, reedsolo and `services.decoding`.
- Limitations: V1/V2 Latin-1 byte mode; perspective, arbitrary rotations, mirrored images and damaged fixed patterns are unsupported.

## ii. Design and exploration

As group leader, I coordinated dependencies, milestones, integration and end-to-end checks. Alongside leading detection and decoding, I contributed to version/ECC selection, codeword recovery and verification of all eight masks and four penalties.

Expanding beyond V1-L required recovering the actual specification. I separated image loading, grid detection, format recovery, codeword correction and payload parsing. Stage diagnostics distinguish geometry failures from correction failures; comparing both format copies rejects contradictory headers. With Fan Zhicheng, I checked byte-capacity boundaries and recovered version/ECC metadata. With Ge Runqin, I checked mask selection against all four penalties. Codeword recovery also required matching extraction, block layout and correction to the selected specification.

## iii. Integration

The GUI's [image-loading action](qr_app/gui/decoding.py#L176) and CLI use `decode_file(path)`, which loads pixels and calls `decode_pixels`. Results supply text, metadata and diagnostics without recording a generation request. Integration checks compare selected settings with generated, exported and decoded results and history.

## iv. Key-function example

```python
from pathlib import Path
from qr_app.services.decoding import load_pixels
from qr_app.core.detection import decode_pixels

gray, _ = load_pixels(Path("evidence/demos/demo_1.png"))
result = decode_pixels(gray)
print(result.text)  # known
```

Given a supported grayscale raster, `decode_pixels` returns text and metadata or raises a descriptive decoding error.

## v. Idiomatic Python

From [read_format](qr_app/core/decoder.py#L44):

```python
candidates = [(level, mask) for level in "LMQH" for mask in range(8)
              if (value ^ format_bits(level, mask)).bit_count() <= 3]
```

The comprehension expresses candidate generation and filtering directly; `bit_count()` replaces a manual counting loop.

## vi. Challenges and lessons

Specification changes affect capacity, codewords and layout across modules. Coordination therefore requires understanding data flow and checking every affected interface. Shared specifications and result structures reduce duplicated logic.

Round trips demonstrate agreement, but cannot independently prove penalty scoring or exclude shared mistakes. This taught me to separate module-rule checks, cross-module consistency and independent reference validation. Clear ownership and communication about interface changes make coordination concrete; malformed inputs and correction limits need explicit coverage.

## Demonstration and verification

![Decoded V2-Q image](evidence/screenshots/decoding.png)

The screenshot recovers `QR coursework`: V2/Q, mask 0, 13 bytes, zero corrected codewords.

[Export/decode](tests/test_workbench.py#L39) checks text/version/ECC/mask; [input editing](tests/test_workbench.py#L60) prevents stale exports. Neither establishes arbitrary-image reliability.

[CI](.gitlab-ci.yml) defines lint and test jobs; local Ruff and all five tests passed.
