# Individual reflection — Lu Zhengyang

**Student ID: 33803834**

## i. Code summary

- Work undertaken: image detection, decoding and shared QR operations.
- Main modules: [detection.py](qr_app/core/detection.py), [decoder.py](qr_app/core/decoder.py).
- Joint-development modules: [specification.py](qr_app/core/specification.py), [codewords.py](qr_app/core/codewords.py), [masking.py](qr_app/core/masking.py).
- Detection/decoding functions: `find_finders`, `decode_pixels`, `read_format`, `decode_matrix`, `parse_payload`.
- Related shared functions: `select_specification`, `recover_blocks`, `mask_pattern`, `apply_mask`, `score_matrix`, `best_mask`.
- Purpose: recover text and keep generation/decoding rules consistent.
- Dependencies: NumPy, reedsolo, shared geometry/specifications and `services.decoding`.
- Limitations: V1/V2 Latin-1 byte mode; unsupported perspective, arbitrary rotations, mirrored images and damaged fixed patterns.

## ii. Design and exploration

I developed the image detector and decoder. A row can resemble a finder pattern by chance, so I checked the same proportions vertically and sampled the full 7×7 pattern. I used three finder centres to estimate the grid and tried four orientations.

I helped implement version and ECC selection, byte limits, codeword recovery, eight masks and four penalty rules. In the decoder, I applied the selected mask a second time to recover data bits and mapped corrected bytes back to their original positions. As group leader, I coordinated responsibilities, dependencies, progress and integration.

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

The comprehension filters candidates as it generates them. `bit_count()` replaces a loop over individual bits.

## vi. Lessons

Two valid format copies can disagree. I reject the image because guessing could select the wrong mask or correction level. I learnt that an encoder and decoder can share a mistake and still agree. An independent set of labelled images would help me distinguish sampling errors from correction failures.

## Demonstration and verification

![Decoded V2-Q image](evidence/screenshots/decoding.png)

The screenshot recovers `QR coursework`: V2/Q, mask 0, 13 bytes, zero corrected codewords.

- [Rotation](tests/test_decoding.py#L16) recovers `known` and V1/L/0 in all four orientations.
- [Conflicting formats](tests/test_decoding.py#L26) must raise an error when two valid headers disagree.
- [Recovery](tests/test_decoding.py#L33) restores the text and identifies damaged codewords 0, 1 and 2.

[GitLab CI](https://csgitlab.reading.ac.uk/cs2ppnu/group-06/cs2pp_cw/-/pipelines/9326) passed Ruff and all 20 tests.
