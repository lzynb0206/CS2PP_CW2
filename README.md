# QR Application — 版本1.0

CS2PP · Python Application Group Project · Development baseline, 10 November 2026.

This baseline implements the core of stages 1 and 2: a handwritten Version 1-L,
ISO-8859-1 byte-mode encoder, mask 0, annotated CLI logs, and a local browser
interface with image download and Information. It is not the complete group submission.

## Run

Use **Python 3.13.9**. The only direct third-party dependencies are **numpy,
reedsolo and matplotlib**, all explicitly named in the assignment. Their own
dependencies are installed automatically; application code imports no additional
third-party libraries. No QR generator library, Tkinter or web framework is used.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python main.py --web
```

On Windows, use `py -3.13 -m venv .venv` and `.venv\Scripts\activate` instead.
Open **http://127.0.0.1:8765**, enter text, generate, and save the PNG. Stop Python
with Ctrl+C. On this Mac, the provided `启动二维码.command` uses the prepared environment.
The pinned package versions record the tested local setup; the lab's Anaconda
2025.12-2 environment still needs verification. Only install missing approved
packages there and document any environment differences.

```sh
python main.py                                       # Interactive CLI input
python main.py --text known --output output/known.png --log output/known.txt
python main.py --demo                                # Five prescribed inputs
python -m unittest discover -s tests -v
```

The CLI prints intermediate steps. `--log` saves them; logs contain the input.
`--output`, `--demo-dir` and `--port` change the destination or local web port.

## Structure

```mermaid
flowchart LR
    CLI[main.py: command line text] --> Core[qr_core.py: encoding and trace]
    Browser[web: text, controls, Information] --> Server[web_app.py: local HTTP]
    Server --> Core
    Core --> RS[reedsolo: 7 ECC bytes]
    Core --> Matrix[numpy: 21 x 21 matrix]
    Matrix --> Image[qr_image.py: matplotlib PNG]
    Image --> File[CLI file or browser download]
    Core --> Log[Annotated text log]
```

The encoder creates the mode/count fields, terminator, padding, data and ECC
codewords, function patterns, zigzag layout, masking and BCH format information.
Version 1 has **no alignment pattern**; it is intentionally omitted. PNGs add a
four-module white quiet zone and scale each module without interpolation.

## Demonstrations and verification

| Input | Expected result |
|---|---|
| `known` | Success |
| `We've succeeded!` | Success |
| `~¡256_-_aA&ñ` | Success |
| `From α to ɷ...` | Unsupported ISO-8859-1 character |
| `Sugarplum_Fairy_Nightmare` | 25 bytes exceeds the 17-byte capacity |

See [the five logs and successful PNGs](demos), [tests](tests/test_qr.py),
[test output](evidence/test-results.txt), and [verification notes](docs/verification.md).
The `known` matrix is checked against an independent fixture sampled from the
assignment's reference image on page 13. Failed samples preserve completed steps.

## Scope, privacy and limitations

Web requests remain on loopback. Inputs are neither stored automatically nor
sent to third parties. Downloaded PNGs/logs are retained by the user. Inputs are
not stripped or silently recoded. The interface reports unsupported characters
and excessive length; it uses text-only DOM insertion for logs and errors.

`generate_qr` supports only Version 1, L and mask 0; it rejects empty strings and
unsupported characters. `QRHandler` is a small, single-process local development
server, not a production hosting service. QR generation does not verify URL
safety; the interface warns about phishing. No mobile-phone scan or lab-PC run
is claimed. The standard-library website with matplotlib rendering requires
confirmation against the interface tools taught in class.

Personal enhancements, personal branches and authorship, GitLab CI, real group
and individual reflections, final demonstrations and submission front-page data
remain for later development. GitHub is a development copy; the specification
requires the final private repository on the school's CSGitLab.

## Sources and provenance

- [Assignment original text](docs/assignment_original.txt), extracted from the
  user-provided CS2PP_CW2.pdf; the [stage 1/2 excerpt](docs/v1_requirements_original.txt)
  is also included verbatim in the `版本1.0` commit body.
- [Thonky QR Code Tutorial](https://www.thonky.com/qr-code-tutorial/): encoding,
  matrix placement, masking and format-information rules; no tutorial code copied.
- [reedsolo documentation](https://pypi.org/project/reedsolo/): RSCodec parameters.
- AI assistance: Codex generated this baseline, documentation and verification.
  It is not represented as independently written student work. The assignment's
  own AI restrictions are reproduced in the original-text file (PDF page 12).
