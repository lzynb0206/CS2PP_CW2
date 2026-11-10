"""Generate a complete presentation result without depending on a user interface."""

from dataclasses import dataclass

from qr_app.core.encoder import EncodingLog, QRInputError, QRResult, generate_qr
from qr_app.core.render import png_bytes


@dataclass
class GenerationOutcome:
    """A successful QR/image, or an input error with the partial encoding trace."""

    log: EncodingLog
    qr: QRResult | None = None
    png: bytes | None = None
    error: str | None = None

    @property
    def successful(self) -> bool:
        return self.qr is not None and self.png is not None and self.error is None


def generate(text: str) -> GenerationOutcome:
    log = EncodingLog()
    try:
        qr = generate_qr(text, log)
    except QRInputError as exc:
        return GenerationOutcome(log=log, error=str(exc))
    return GenerationOutcome(log=log, qr=qr, png=png_bytes(qr.matrix))
