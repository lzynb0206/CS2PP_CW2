"""Command-line input and coursework demonstrations, sharing the desktop service."""

from pathlib import Path
import sys

from qr_app.core.encoder import DEMO_TEXTS
from qr_app.services.files import export_image, export_log
from qr_app.services.generation import generate
from qr_app.services.history import HistoryStore


def run_decode(path: Path, output: Path | None = None, log_path: Path | None = None) -> int:
    """Codex-assisted import flow; output files contain exact text without a suffix."""
    from qr_app.services.decoding import decode_file
    from qr_app.services.files import write_bytes
    outcome = decode_file(path)
    if log_path is not None:
        write_bytes(log_path, outcome.log.text().encode("utf-8"))
    if not outcome.successful:
        print(f"解码失败: {outcome.error}", file=sys.stderr)
        return 2
    if output is not None:
        write_bytes(output, outcome.result.text.encode("utf-8"))
    print(outcome.result.text, end="")
    return 0


def run_cli(text: str | None, output: Path, log_path: Path | None, history: HistoryStore,
            mask: int | None = None) -> int:
    if text is None:
        text = input("Text (ISO-8859-1, 1-17 bytes): ")
    outcome = generate(text, history=history, source="cli", mask=mask,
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


def run_demos(directory: Path, history: HistoryStore, mask: int | None = None) -> int:
    for index, text in enumerate(DEMO_TEXTS, start=1):
        outcome = generate(text, history=history, source="demo", mask=mask, options={"sample": index})
        if outcome.history_error:
            print(f"History not saved: {outcome.history_error}", file=sys.stderr)
        export_log(outcome, directory / f"demo_{index}.txt")
        if outcome.successful:
            export_image(outcome, directory / f"demo_{index}.png")
        status = "SUCCESS" if outcome.successful else f"EXPECTED FAILURE: {outcome.error}"
        print(f"demo_{index}: {status}")
    return 0
