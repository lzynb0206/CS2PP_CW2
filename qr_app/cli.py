"""Command-line input and coursework demonstrations, sharing the desktop service."""

from pathlib import Path

from qr_app.core.encoder import DEMO_TEXTS
from qr_app.services.files import export_image, export_log
from qr_app.services.generation import generate


def run_cli(text: str | None, output: Path, log_path: Path | None) -> int:
    if text is None:
        text = input("Text (ISO-8859-1, 1-17 bytes): ")
    outcome = generate(text)
    print(outcome.log.text())
    if log_path is not None:
        export_log(outcome, log_path)
    if not outcome.successful:
        return 2
    export_image(outcome, output)
    print(f"Saved PNG: {output.resolve()}")
    return 0


def run_demos(directory: Path) -> int:
    for index, text in enumerate(DEMO_TEXTS, start=1):
        outcome = generate(text)
        export_log(outcome, directory / f"demo_{index}.txt")
        if outcome.successful:
            export_image(outcome, directory / f"demo_{index}.png")
        status = "SUCCESS" if outcome.successful else f"EXPECTED FAILURE: {outcome.error}"
        print(f"demo_{index}: {status}")
    return 0
