# Individual reflection — Lu Zhengyang

**Student ID: 33803834**

## i. Code summary

- Enhancement: QR image decoding.
- Modules, attributed in README: [detection.py](qr_app/core/detection.py), [decoder.py](qr_app/core/decoder.py).
- Key functions: `decode_pixels`, `decode_matrix`, `read_format`.
- Purpose: recover original text from a supported QR image.
- Dependencies: NumPy, shared QR geometry/masks/specifications, reedsolo recovery; called through `services.decoding`.
- Limitations: perspective, arbitrary rotations, mirrored images and damaged fixed patterns.

## ii. Design and exploration

The recorded implementation began with V1-L decoding (`7e40adf`, 15 November), then expanded alongside V1/V2 and L/M/Q/H support (`5046c8d`). This exposed a dependency: decoding must recover the actual specification rather than assume the original 21-by-21 layout.

The design separates image loading, grid detection, format recovery and payload parsing. Each stage retains diagnostics, so an unreadable image can be distinguished from unsupported encoding or failed correction. Comparing both format copies avoids accepting contradictory headers. Reusing encoder geometry improves integration but risks matching encoder/decoder mistakes; an internal round trip alone is insufficient independent verification.

## iii. Integration

The GUI's [image-loading action](qr_app/gui/decoding.py#L176) calls `decode_file(path)`, which loads pixels and calls `decode_pixels`. The result supplies text, matrix and diagnostics without adding a generation-history entry.

## iv. Key-function example

```python
from pathlib import Path
from qr_app.services.decoding import load_pixels
from qr_app.core.detection import decode_pixels

gray, _ = load_pixels(Path("evidence/demos/demo_1.png"))
result = decode_pixels(gray)
print(result.text)  # known
```

Given a supported grayscale raster, `decode_pixels` returns decoded text and metadata, or raises a descriptive decoding error.

## v. Idiomatic Python

From [read_format](qr_app/core/decoder.py#L44):

```python
candidates = [(level, mask) for level in "LMQH" for mask in range(8)
              if (value ^ format_bits(level, mask)).bit_count() <= 3]
```

The comprehension directly expresses candidate generation and filtering; `bit_count()` avoids a manual bit-counting loop.

## vi. Challenges and revision

Separating geometry failure from correctable payload damage is essential. If revising this enhancement, I would restore independent reference fixtures removed in cleanup, test malformed inputs and correction limits, and retain strict scope errors before adding perspective handling.

## Demonstration and verification

![Decoded V2-Q image](evidence/screenshots/decoding.png)

The screenshot recovers `QR coursework`: V2/Q, mask 0, 13 bytes, zero corrected codewords.

[Sample export/decode](tests/test_workbench.py#L39) checks text/version/ECC/mask; [input editing](tests/test_workbench.py#L60) rejects stale exports. Neither proves arbitrary-image decoding.

[CI configuration](.gitlab-ci.yml) defines lint and unit-test jobs. Local checks passed Ruff and all five tests.
