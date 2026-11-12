"""Generate a complete presentation result without depending on a user interface."""

from dataclasses import dataclass
from datetime import datetime

from qr_app.core.encoder import EncodingLog, QRInputError, QRResult, generate_qr
from qr_app.core.render import png_bytes
from qr_app.core.appearance import Appearance
from qr_app.services.history import HistoryError, HistoryStore


@dataclass
class GenerationOutcome:
    """A successful QR/image, or an input error with the partial encoding trace."""

    log: EncodingLog
    qr: QRResult | None = None
    png: bytes | None = None
    error: str | None = None
    history_error: str | None = None
    appearance: Appearance = Appearance()

    @property
    def successful(self) -> bool:
        return self.qr is not None and self.png is not None and self.error is None


def generate(text: str, *, history: HistoryStore | None = None,
             source: str = "desktop", options: dict | None = None,
             appearance: Appearance | None = None, mask: int | None = None) -> GenerationOutcome:
    style = appearance or Appearance()
    timestamp = datetime.now().astimezone().isoformat(timespec="microseconds")
    log = EncodingLog()
    qr = None
    try:
        style.validate()
        qr = generate_qr(text, log, mask=mask)
        outcome = GenerationOutcome(log=log, qr=qr, png=png_bytes(qr.matrix, appearance=style))
    except QRInputError as exc:
        outcome = GenerationOutcome(log=log, qr=qr, error=str(exc))
    except (OSError, ValueError, RuntimeError) as exc:
        log.add("ERROR", str(exc))
        outcome = GenerationOutcome(log=log, qr=qr, error=str(exc))
    outcome.appearance = style
    if history is not None:
        settings = dict(options or {})
        settings.update(source=source, encoding="ISO-8859-1", mode="byte",
                        image_scale=style.scale, quiet_zone=style.quiet_zone)
        # Keep selected settings even when validation fails; never invent a successful render.
        settings["appearance"] = style.options()
        settings["mask_requested"] = "auto" if mask is None else mask
        if qr is not None:
            settings["best_mask"] = qr.best_mask
            settings["mask_scores"] = [score.as_dict() for score in qr.mask_scores]
        try:
            history.record(text, successful=outcome.successful, timestamp=timestamp,
                           options=settings, error=outcome.error or "", mask=qr.mask if qr else None)
        except HistoryError as exc:
            # A storage problem must not discard a valid QR or pretend it was logged.
            outcome.history_error = str(exc)
    return outcome
