"""Generate a complete presentation result without depending on a user interface."""

from dataclasses import dataclass
from datetime import datetime

from qr_app.core.encoder import EncodingLog, QRInputError, QRResult, generate_qr
from qr_app.core.render import png_bytes
from qr_app.core.appearance import Appearance
from qr_app.services.history import HistoryError, HistoryStore
from qr_app.i18n import exception_text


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

    @property
    def modules(self) -> int:
        return self.appearance.modules_for(self.qr.matrix.shape[0] if self.qr else 21)


def generate(text: str, *, history: HistoryStore | None = None,
             source: str = "desktop", options: dict | None = None,
             appearance: Appearance | None = None, mask: int | None = None,
             version: int | None = None, ecc_level: str | None = None) -> GenerationOutcome:
    style = appearance or Appearance()
    timestamp = datetime.now().astimezone().isoformat(timespec="microseconds")
    log = EncodingLog()
    qr = None
    try:
        style.validate()
        # Codex-assisted version/ECC selection; carry final values into history.
        qr = generate_qr(text, log, mask=mask, version=version, ecc_level=ecc_level)
        outcome = GenerationOutcome(log=log, qr=qr, png=png_bytes(qr.matrix, appearance=style))
    except QRInputError as exc:
        outcome = GenerationOutcome(log=log, qr=qr, error=exception_text(exc))
    except (OSError, ValueError, RuntimeError) as exc:
        log.add("ERROR", exception_text(exc))
        outcome = GenerationOutcome(log=log, qr=qr, error=exception_text(exc))
    outcome.appearance = style
    if history is not None:
        settings = dict(options or {})
        settings.update(source=source, encoding="ISO-8859-1", mode="byte",
                        image_scale=style.scale, quiet_zone=style.quiet_zone)
        # Keep selected settings even when validation fails; never invent a successful render.
        settings["appearance"] = style.options()
        settings["mask_requested"] = "auto" if mask is None else mask
        settings["version_requested"] = "auto" if version is None else version
        settings["ecc_requested"] = "auto" if ecc_level is None else ecc_level
        if qr is not None:
            settings["best_mask"] = qr.best_mask
            settings["mask_scores"] = [score.as_dict() for score in qr.mask_scores]
            settings["capacity_bytes"] = qr.specification.capacity
            settings["data_codewords"] = qr.specification.data_codewords
            settings["ecc_codewords"] = qr.specification.ecc_codewords
            settings["matrix_size"] = qr.matrix.shape[0]
        try:
            history.record(text, successful=outcome.successful, timestamp=timestamp,
                           options=settings, error=outcome.error or "", mask=qr.mask if qr else None,
                           version=qr.version if qr else version,
                           ecc_level=qr.ecc_level if qr else ecc_level)
        except HistoryError as exc:
            # A storage problem must not discard a valid QR or pretend it was logged.
            outcome.history_error = exception_text(exc)
    return outcome
