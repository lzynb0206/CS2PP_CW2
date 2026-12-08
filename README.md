# QR Workbench

Generate a QR code from text or recover text from a QR image. The five worked examples below trace the encoding process.

| Submission information | Value |
|---|---|
| Module | CS2PP |
| Assignment report Title | Python Application Group Project |
| Group | Group-06 (CS2PPNU) |
| Date of submission | 2026.12.8 |
| Actual hours spent | 110 person-hours across five group members |
| Learning aids | Course materials and references below |
| CSGitLab project URL | <https://csgitlab.reading.ac.uk/cs2ppnu/group-06/cs2pp_cw> |

| Project authors | UoR student number | NUIST student number |
|---|---|---|
| Lu Zhengyang | 33803834 | 202483710010 |
| Fan Zhicheng | 33803792 | 202483710044 |
| Ge Runqin | 33803846 | 202483710048 |
| Wan Chen | 33804466 | 202483710065 |
| Wang Yuheng | 33804474 | 202483710068 |

## Installation and operation

Use **Python 3.13.9**. Create an environment in the project directory:

```sh
# macOS / Linux
python3 -m venv .venv
source .venv/bin/activate
```

```bat
:: Windows Command Prompt
py -3.13 -m venv .venv
.venv\Scripts\activate.bat
```

Then:

```sh
python --version
python -m pip install -r requirements.txt
python main.py
```

[requirements.txt](requirements.txt) pins NumPy, reedsolo, matplotlib, pandas and PyQt5; pip installs dependencies. This separate environment differs from the course's Anaconda 2025.12-2 setup.

Enter text and generate, or load a sample. Save PNG exports the result. Input/settings changes invalidate old output. Defaults select the smallest fitting version, lowest fitting ECC and lowest-penalty mask; manual selections remain fixed. ISO-8859-1 byte mode preserves whitespace, permits up to 7–32 bytes depending on settings, and rejects unsupported characters or excess length.

The preview provides access to appearance settings and history. Details show logs, matrices, scores and eight navigable encoding stages. Decode image imports PNG/JPEG/BMP; copy or save recovered text. Information explains data and safety.

```sh
python main.py --cli --qr-version 1 --ecc L --mask 0
python main.py --text known --output output/known.png --log output/known.txt
python main.py --decode evidence/demos/demo_1.png --decoded-output output/decoded.txt
python main.py --help
```

`--qr-version`, `--ecc`, `--mask`, `--output`, `--log`, `--demo-dir` and `--history-file` control settings/files. Viewing history adds no requests.

## Architecture

Arrows show calls/data flow; labels identify dependencies and inputs/outputs.

```mermaid
flowchart TD
    U[User text and settings] --> UI[PyQt5 GUI or argparse CLI]
    UI --> G[services.generation]
    G --> E[core.encoder / specification / masking / codewords]
    E --> N[NumPy matrices and reedsolo ECC]
    E --> R[core.render: matplotlib]
    R --> P[PNG: preview or saved file]
    E --> S[Logs, matrix and step snapshots]
    S --> UI
    G --> H[services.history: pandas]
    H <--> C[Local CSV]
    H --> A[GUI table and matplotlib charts]
    I[Imported PNG / JPEG / BMP] --> Q[services.decoding: Qt image I/O]
    Q --> D[core.detection / decoder: NumPy and reedsolo]
    D --> T[Recovered text and diagnostics]
    T --> UI
```

## Enhancements and team contributions

| Member | Share | Work completed |
|---|---:|---|
| Lu Zhengyang | 50% | Led [QR image detection](qr_app/core/detection.py) and [decoding](qr_app/core/decoder.py). Coordinated module dependencies, milestones and end-to-end checks. Contributed to version and error correction level selection, [codeword recovery](qr_app/core/codewords.py), and verification of the eight masks and four penalty rules. |
| Fan Zhicheng | 12.5% | Implemented [V1/V2 and L/M/Q/H selection](qr_app/core/specification.py), including capacity checks and block layout. With Lu Zhengyang, tested capacity boundaries and checked that decoding recovered the selected version and error correction level. |
| Ge Runqin | 12.5% | Implemented [mask scoring](qr_app/core/masking.py) and the [score table](qr_app/gui/masks.py). With Lu Zhengyang, checked all four penalty rules, automatic selection of the lowest-scoring mask and manual mask selection. |
| Wan Chen | 12.5% | Connected the [CLI](qr_app/cli.py) and [GUI](qr_app/gui/controller.py) to the same [generation service](qr_app/services/generation.py). Implemented [persistent history](qr_app/services/history.py) and [usage charts](qr_app/gui/history.py). Verified that both interfaces produced the same matrix for the same settings and input, and that each request was recorded once. |
| Wang Yuheng | 12.5% | Built the [eight-step Process view](qr_app/gui/process.py) with annotated [snapshots](qr_app/core/steps.py) and manual navigation. Implemented [accessible QR appearance settings](qr_app/gui/appearance.py) and checked snapshot order, contrast, quiet zones and [PNG export dimensions](qr_app/core/render.py). |

## Programming paradigms

**Imperative:** [format_bits](qr_app/core/encoder.py#L68) updates the polynomial remainder until BCH division finishes:

```python
while remainder.bit_length() >= generator.bit_length():
    remainder ^= generator << (remainder.bit_length() - generator.bit_length())
```

**Functional:** [best_mask](qr_app/core/masking.py#L102) uses a higher-order selection and pure key function without mutating scores:

```python
def best_mask(scores) -> int:
    return min(scores, key=lambda score: (score.total, score.mask)).mask
```

**Object-oriented:** [MaskScore](qr_app/core/masking.py#L17) groups penalty fields and exposes a derived property:

```python
@property
def total(self) -> int:
    return self.n1 + self.n2 + self.n3 + self.n4
```

## Demonstration evidence

Regenerate the five **V1/L/mask-0** traces separately from ordinary usage history:

```sh
python main.py --demo --qr-version 1 --ecc L --mask 0 --demo-dir evidence/demos --history-file data/demo_history.csv
```

| Required input | Annotated trace | Expected result |
|---|---|---|
| `known` | [1](evidence/demos/demo_1.txt) | Success |
| `We've succeeded!` | [2](evidence/demos/demo_2.txt) | Success |
| `~¡256_-_aA&ñ` | [3](evidence/demos/demo_3.txt) | Success |
| `From α to ɷ...` | [4](evidence/demos/demo_4.txt) | Unsupported character; partial trace retained |
| `Sugarplum_Fairy_Nightmare` | [5](evidence/demos/demo_5.txt) | 25 bytes exceed V1-L capacity; partial trace retained |

These macOS screenshots use sample inputs.

![V2-Q, manually selected mask 0, and annotated mask application](evidence/screenshots/workbench.png)

![Eight masks: N1–N4, totals, chosen/lowest markers](evidence/screenshots/mask-scores.png)

![Warm-background colours, external frame, quiet zone and contrast feedback](evidence/screenshots/appearance.png)

![Charts include successes and a failed request](evidence/screenshots/statistics.png)

![Recorded inputs, settings, identifiers and details](evidence/screenshots/history.png)

![V2-Q image decoded to QR coursework](evidence/screenshots/decoding.png)

The [Information window](evidence/screenshots/information-en.png) explains input handling, local history and QR link safety.

## Weaknesses, data and security

[select_specification](qr_app/core/specification.py#L77) limits versions; [generate_qr](qr_app/core/encoder.py#L148) limits text to ISO-8859-1. [decode_pixels](qr_app/core/detection.py#L117) assumes one well-formed symbol; camera perspective and arbitrary rotations are unsupported. [Appearance.validate](qr_app/core/appearance.py#L49) checks colours and geometry, not device scan certification. Step-image export is absent.

[HistoryStore.record](qr_app/services/history.py#L107) saves raw text, including failed attempts, in unencrypted `data/generation_history.csv` by default (`--history-file` overrides). The application does not upload or synchronise it. Clearing input does not erase records: close the application and delete this file to clear them. Avoid sensitive inputs; treat CSV text as text when using spreadsheets. [HistoryStore.read](qr_app/services/history.py#L66) loads all rows, limiting scalability. QR links are not checked for phishing; verify destinations before opening them.

## Tests and GitLab CI

Run these checks in the project environment:

```sh
python -m pip install ruff==0.15.1
python -m ruff check --no-cache main.py qr_app tests
python -m unittest discover -v
```

[GitLab CI](.gitlab-ci.yml) runs lint, then the test suite. The GUI tests use Qt offscreen and temporary files.

| Interaction | Expected result |
|---|---|
| [Load a sample](tests/test_workbench.py#L39) | One click previews a QR code. Its exported PNG decodes to the selected text, V2/Q and mask 5. History gains one entry. |
| [Edit generated input](tests/test_workbench.py#L60) | Editing clears the preview and encoding details, disables export and preserves history. Generating again exports the new text. |
| [Apply a low-contrast colour](tests/test_workbench.py#L84) | Light grey on white disables Apply and clears the draft preview. Darkening the modules restores the preview and enables Apply. |

Two [regression tests](tests/test_history_and_demos.py) check concurrent history writes and cleanup of obsolete demo images.

## Reflection and submission links

Group reflection (`group_reflection.md`, 300-word limit): ______

Individual reflections (400-word limit each) contain test evidence. Each member still needs to complete their personal account and demonstration. A permitted private-repository link may be used instead.

- [Lu Zhengyang](individual_33803834.md)
- [Fan Zhicheng](individual_33803792.md)
- [Ge Runqin](individual_33803846.md)
- [Wan Chen](individual_33804466.md)
- [Wang Yuheng](individual_33804474.md)

Successful school GitLab pipeline: ______

Individual branch merges: ______

## References

- *CS2PP Coursework 2* (2026), pp. 3–7, 11–13; GUI lecture and Week 09 practical, Blackboard.
- Thonky. [QR Code Tutorial](https://www.thonky.com/qr-code-tutorial/): encoding, placement and format information.
- Project Nayuki. [QR Code generator](https://www.nayuki.io/page/qr-code-generator-library): specification tables and penalty interpretation; not imported as a runtime library.
- Riverbank Computing. [PyQt5 Reference Guide](https://www.riverbankcomputing.com/static/Docs/PyQt5/).
