"""Atomic file writes and explicit image/encoding-log exports."""

import os
from pathlib import Path
from tempfile import NamedTemporaryFile

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from qr_app.services.generation import GenerationOutcome


def write_bytes(path: Path, content: bytes) -> None:
    """Replace a complete file only after a temporary write succeeds."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with NamedTemporaryFile(dir=path.parent, prefix=f".{path.name}.", delete=False) as stream:
            temporary = Path(stream.name)
            stream.write(content)
        os.replace(temporary, path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def export_image(outcome: "GenerationOutcome", path: Path) -> None:
    if not outcome.successful:
        raise ValueError("Generate a valid QR code before saving an image.")
    write_bytes(path, outcome.png)


def export_log(outcome: "GenerationOutcome", path: Path, *, language="zh") -> None:
    write_bytes(path, outcome.log.text(language).encode("utf-8"))
