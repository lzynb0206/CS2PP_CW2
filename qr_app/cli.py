"""Command-line input and coursework demonstrations, sharing the desktop service.

The input prompt reports capacity for the selected version and ECC level.
"""

from pathlib import Path
import sys

from qr_app.core.encoder import DEMO_TEXTS
from qr_app.services.files import export_image, export_log
from qr_app.services.generation import generate
from qr_app.services.history import HistoryStore


def run_decode(path: Path, output: Path | None = None, log_path: Path | None = None) -> int:
    """Write the decoded text exactly, including its original whitespace."""
    from qr_app.services.decoding import decode_file
    from qr_app.services.files import write_bytes
    outcome = decode_file(path)
    if log_path is not None:
        write_bytes(log_path, outcome.log.text().encode("utf-8"))
    if not outcome.successful:
        print(f"Decoding failed: {outcome.error}", file=sys.stderr)
        return 2
    if output is not None:
        write_bytes(output, outcome.result.text.encode("utf-8"))
    print(outcome.result.text, end="")
    return 0


def run_cli(text: str | None, output: Path, log_path: Path | None, history: HistoryStore,
            mask: int | None = None, version: int | None = None, ecc_level: str | None = None) -> int:
    if text is None:
        from qr_app.core.specification import candidates
        capacities = ", ".join(f"V{s.version}-{s.ecc_level}: {s.capacity}" for s in candidates(version, ecc_level))
        text = input(f"Text (ISO-8859-1; byte capacities {capacities}): ")
    outcome = generate(text, history=history, source="cli", mask=mask,
                       version=version, ecc_level=ecc_level,
                       options={"png_output": str(output), "log_output": str(log_path) if log_path else None})
    if outcome.history_error:
        print(f"History not saved: {outcome.history_error}", file=sys.stderr)
    print(outcome.log.text())
    if log_path is not None:
        export_log(outcome, log_path)
    if not outcome.successful:
        return 2
    export_image(outcome, output)
    print(f"Saved PNG: {output.resolve()}")
    return 0


def run_demos(directory: Path, history: HistoryStore, mask: int | None = None,
              version: int | None = None, ecc_level: str | None = None) -> int:
    for index, text in enumerate(DEMO_TEXTS, start=1):
        outcome = generate(text, history=history, source="demo", mask=mask, options={"sample": index},
                           version=version, ecc_level=ecc_level)
        if outcome.history_error:
            print(f"History not saved: {outcome.history_error}", file=sys.stderr)
        image_path = directory / f"demo_{index}.png"
        if outcome.successful:
            export_image(outcome, image_path)
        else:
            image_path.unlink(missing_ok=True)
        export_log(outcome, directory / f"demo_{index}.txt")
        status = "SUCCESS" if outcome.successful else f"FAILED: {outcome.error}"
        print(f"demo_{index}: {status}")
    return 0
