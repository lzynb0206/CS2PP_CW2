# Python Application Group Project

| Submission information | Value |
|---|---|
| Module | CS2PP |
| Assignment | Python Application Group Project — QR Application: CLI, GUI and Extensions |
| Group | 6; full Blackboard group code: ______ |
| Author | Lu Zhengyang |
| UoR student number | 3380384 — supplied number has seven digits; confirm the required eight-digit ID |
| NUIST student number | 202483710010 |
| Other members / student numbers | ______ |
| Submission date | ______ |
| Actual hours spent | ______ |
| Learning aids | Course materials, references below, OpenAI Codex |
| CSGitLab project URL | ______ |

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

[requirements.txt](requirements.txt) pins NumPy, reedsolo, matplotlib, pandas and PyQt5; pip installs dependencies. This separate environment differs from the course's Anaconda 2025.12-2 setup. Lab-PC validation remains pending.

Enter text and generate, or load a sample. Save PNG exports the result. Input/settings changes invalidate old output. Defaults select the smallest fitting version, lowest fitting ECC and lowest-penalty mask; manual selections remain fixed. ISO-8859-1 byte mode preserves whitespace, permits up to 7–32 bytes depending on settings, and rejects unsupported characters or excess length.

Preview controls open appearance, history and language switching. Details show logs, matrices, scores and eight navigable encoding stages. Decode image imports PNG/JPEG/BMP; copy or save recovered text. Information explains data and safety.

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

## Enhancements and authors

Human contributions await confirmation.

| Enhancement | Main implementation | Student author |
|---|---|---|
| V1/V2 and L/M/Q/H | [specification](qr_app/core/specification.py), [codewords](qr_app/core/codewords.py) | ______ |
| Eight masks and four penalties | [masking](qr_app/core/masking.py) | ______ |
| Annotated encoding stages | [steps](qr_app/core/steps.py), [process view](qr_app/gui/process.py) | ______ |
| Accessible appearance | [appearance](qr_app/core/appearance.py), [editor](qr_app/gui/appearance.py) | ______ |
| Persistent history and analytics | [history service](qr_app/services/history.py), [charts](qr_app/gui/history.py) | ______ |
| Image-to-text decoding | [detection](qr_app/core/detection.py), [decoder](qr_app/core/decoder.py) | ______ |

## Programming paradigms

**Imperative:** [format_bits](qr_app/core/encoder.py#L69) updates the polynomial remainder until BCH division finishes:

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

Actual macOS captures from one session, 6 December 2026, use synthetic inputs; phone/lab-PC verification remains pending.

![V2-Q, manually selected mask 0, and annotated mask application](evidence/screenshots/workbench.png)

![Eight masks: N1–N4, totals, chosen/lowest markers](evidence/screenshots/mask-scores.png)

![Warm-background colours, external frame, quiet zone and contrast feedback](evidence/screenshots/appearance.png)

![Charts include successes and a failed request](evidence/screenshots/statistics.png)

![Recorded inputs, settings, identifiers and details](evidence/screenshots/history.png)

![V2-Q image decoded to QR coursework](evidence/screenshots/decoding.png)

[Chinese Information](evidence/screenshots/information-zh.png) / [English Information](evidence/screenshots/information-en.png) show the same data and safety guidance.

## Weaknesses, data and security

[select_specification](qr_app/core/specification.py#L78) limits versions; [generate_qr](qr_app/core/encoder.py#L149) limits text to ISO-8859-1. [decode_pixels](qr_app/core/detection.py#L119) assumes one well-formed symbol; camera perspective and arbitrary rotations are unsupported. [Appearance.validate](qr_app/core/appearance.py#L50) checks colours and geometry, not device scan certification. Step-image export is absent.

[HistoryStore.record](qr_app/services/history.py#L100) saves raw text, including failed attempts, in unencrypted `data/generation_history.csv` by default (`--history-file` overrides). The application does not upload or synchronise it. Clearing input does not erase records: close the application and delete this file to clear them. Avoid sensitive inputs; treat CSV text as text when using spreadsheets. [HistoryStore.read](qr_app/services/history.py#L59) loads all rows, limiting scalability. QR links are not checked for phishing; verify destinations before opening them.

## Reflection and submission links

Group reflection: ______ (`group_reflection.md`, 300-word limit).

Individual reflections: ______ (each `individual_<eight-digit-ID>.md`, 400-word limit; or a permitted private-repository link).

Tests / successful GitLab CI / branch merges / lab and phone demonstrations: ______. These remain unsubmitted; local checks do not replace them.

## References and AI use

- *CS2PP Coursework 2* (2026), pp. 3–7, 11–13; GUI lecture and Week 09 practical, Blackboard.
- Thonky. [QR Code Tutorial](https://www.thonky.com/qr-code-tutorial/): encoding, placement and format information.
- Project Nayuki. [QR Code generator](https://www.nayuki.io/page/qr-code-generator-library): specification tables and penalty interpretation; not imported as a runtime library.
- Riverbank Computing. [PyQt5 Reference Guide](https://www.riverbankcomputing.com/static/Docs/PyQt5/).

OpenAI Codex generated/revised substantial code, tests, UI and documentation, including this README, and ran checks/captured screenshots. This AI-generated draft requires student review. Coursework restrictions on direct submission and iterative co-creation still apply; disclosure alone does not establish compliance. Record human contributions accurately.
