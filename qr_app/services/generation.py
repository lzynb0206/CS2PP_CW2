"""Generate a complete presentation result without depending on a user interface."""

from dataclasses import dataclass
from datetime import datetime

from qr_app.core.encoder import EncodingLog, QRInputError, QRResult, generate_qr
from qr_app.core.render import png_bytes
from qr_app.services.history import HistoryError, HistoryStore


@dataclass
class GenerationOutcome:
    """A successful QR/image, or an input error with the partial encoding trace."""

    log: EncodingLog
    qr: QRResult | None = None
    png: bytes | None = None
    error: str | None = None
    history_error: str | None = None

    @property
    def successful(self) -> bool:
        return self.qr is not None and self.png is not None and self.error is None


def generate(text: str, *, history: HistoryStore | None = None,
             source: str = "desktop", options: dict | None = None) -> GenerationOutcome:
    timestamp = datetime.now().astimezone().isoformat(timespec="microseconds")
    log = EncodingLog()
    try:
        qr = generate_qr(text, log)
        outcome = GenerationOutcome(log=log, qr=qr, png=png_bytes(qr.matrix))
    except QRInputError as exc:
        outcome = GenerationOutcome(log=log, error=str(exc))
    except (OSError, ValueError, RuntimeError) as exc:
        log.add("ERROR", str(exc))
        outcome = GenerationOutcome(log=log, error=str(exc))
    if history is not None:
        settings = dict(options or {})
        settings.update(source=source, encoding="ISO-8859-1", mode="byte",
                        image_scale=16, quiet_zone=4)
        try:
            history.record(text, successful=outcome.successful, timestamp=timestamp,
                           options=settings, error=outcome.error or "")
        except HistoryError as exc:
            # A storage problem must not discard a valid QR or pretend it was logged.
            outcome.history_error = str(exc)
    return outcome
