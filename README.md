# QR Workbench

Generate a QR code from text or recover text from a QR image. The five worked examples below trace the encoding process.

| Submission information | Value |
|---|---|
| Module | CS2PP |
| Assignment report Title | Python Application Group Project |
| Group | Group-06 (CS2PPNU) |
| Date of submission | 2026.12.12 |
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

| Member | Work completed |
|---|---|
| Lu Zhengyang | Led [image detection](qr_app/core/detection.py) and [decoding](qr_app/core/decoder.py). Contributed to developing version/ECC selection, [codeword recovery](qr_app/core/codewords.py), eight masks and four penalty rules. As group leader, coordinated responsibilities, dependencies, integration and end-to-end checks. |
| Fan Zhicheng | Primarily developed [V1/V2 and L/M/Q/H selection](qr_app/core/specification.py), capacity checks and block parameters. Lu Zhengyang contributed to selection/capacity implementation and integration with decoding. |
| Ge Runqin | Primarily developed [masking/scoring](qr_app/core/masking.py) and the [score table](qr_app/gui/masks.py). Lu Zhengyang contributed to mask/penalty implementation and integration with generation and decoding. |
| Wan Chen | Connected [CLI](qr_app/cli.py) and [GUI](qr_app/gui/controller.py) through the [generation service](qr_app/services/generation.py); developed [history](qr_app/services/history.py) and [analytics](qr_app/gui/history.py). Collaborated with Lu Zhengyang on integration of settings, results and records; checked consistency and one entry per request. |
| Wang Yuheng | Built the [eight-step walkthrough](qr_app/gui/process.py) using annotated [snapshots](qr_app/core/steps.py) and manual navigation; developed [appearance settings](qr_app/gui/appearance.py). Collaborated with Lu Zhengyang on generation/display integration; checked snapshot order, contrast, quiet zones and [PNG dimensions](qr_app/core/render.py). |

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

The [verified pipeline](https://csgitlab.reading.ac.uk/cs2ppnu/group-06/cs2pp_cw/-/pipelines/9326) passed Ruff and all 20 tests on Python 3.13.9. The 15 additional tests cover [decoding](tests/test_decoding.py), [capacity](tests/test_specification.py), [mask penalties](tests/test_masking.py), [history](tests/test_history.py) and [walkthrough navigation](tests/test_steps.py).

## Reflection and submission links

[Group reflection](group_reflection.md) — teamwork, integration and effort weights.

Individual reflections cover code summaries, design exploration, integration, usage, idiomatic Python, technical challenges, lessons learned and annotated demonstrations.

- [Lu Zhengyang](individual_33803834.md)
- [Fan Zhicheng](individual_33803792.md)
- [Ge Runqin](individual_33803846.md)
- [Wan Chen](individual_33804466.md)
- [Wang Yuheng](individual_33804474.md)

## References

- *CS2PP Coursework 2* (2026), pp. 3–7, 11–13; GUI lecture and Week 09 practical, Blackboard.
- Thonky. [QR Code Tutorial](https://www.thonky.com/qr-code-tutorial/): encoding, placement and format information.
- Project Nayuki. [QR Code generator](https://www.nayuki.io/page/qr-code-generator-library): specification tables and penalty interpretation; not imported as a runtime library.
- Riverbank Computing. [PyQt5 Reference Guide](https://www.riverbankcomputing.com/static/Docs/PyQt5/).
