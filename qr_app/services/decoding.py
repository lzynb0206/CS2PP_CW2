"""Image I/O adapter and decode outcome; Qt reads pixels, never QR content.

Unlike the generation service, this adapter uses existing QtGui for PNG/JPEG/BMP
loading, including headless CLI use. Detection and decoding remain pure NumPy.
"""

from dataclasses import dataclass
from pathlib import Path
import numpy as np
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QImage, QImageReader

from qr_app.core.decoder import DecodeResult, QRDecodeError
from qr_app.core.detection import MAX_PIXELS, MAX_SIDE, decode_pixels
from qr_app.core.encoder import EncodingLog

MAX_FILE_BYTES = 32 * 1024 * 1024


@dataclass
class DecodeOutcome:
    log: EncodingLog
    result: DecodeResult | None = None
    thumbnail: QImage | None = None
    error: str | None = None

    @property
    def successful(self):
        return self.result is not None and self.error is None


def load_pixels(path: Path):
    """Bound allocations before reading; composite transparency onto white."""
    path = Path(path)
    if not path.is_file():
        raise QRDecodeError('The image does not exist or is not a regular file.')
    if path.stat().st_size > MAX_FILE_BYTES:
        raise QRDecodeError('The image exceeds 32 MiB. Resize or crop it and try again.')
    reader = QImageReader(str(path))
    reader.setDecideFormatFromContent(True)
    if bytes(reader.format()).lower() not in (b"png", b"jpeg", b"jpg", b"bmp"):
        raise QRDecodeError('Unable to read the image. PNG, JPEG and BMP are supported; changing the extension alone does not convert the file.')
    size = reader.size()
    if not size.isValid() or min(size.width(), size.height()) < 21 or max(size.width(), size.height()) > MAX_SIDE or size.width() * size.height() > MAX_PIXELS:
        raise QRDecodeError('Unsupported image dimensions: at least 21 × 21, no side above 4096, and no more than 16 million pixels.')
    image = reader.read()
    if image.isNull():
        raise QRDecodeError(f'The image is damaged or unreadable: {reader.errorString()}')
    rgba = image.convertToFormat(QImage.Format_RGBA8888)
    # PyQt5 exposes an unsized sip.voidptr. Bound it to the owned QImage buffer
    # before NumPy reads it, including any padding at the end of each row.
    buffer = rgba.constBits()
    buffer.setsize(rgba.byteCount())
    pixels = np.frombuffer(buffer, dtype=np.uint8).reshape(rgba.height(), rgba.bytesPerLine())
    pixels = pixels[:, :rgba.width() * 4].reshape(rgba.height(), rgba.width(), 4)
    # Integer luma; intermediates are widened to avoid uint8 overflow.
    gray = (pixels[:, :, 0].astype(np.uint32) * 299 + pixels[:, :, 1].astype(np.uint32) * 587 +
            pixels[:, :, 2].astype(np.uint32) * 114 + 500) // 1000
    alpha = pixels[:, :, 3].astype(np.uint32)
    gray = ((gray * alpha + 255 * (255 - alpha) + 127) // 255).astype(np.uint8)
    thumbnail = image.scaled(640, 640, Qt.KeepAspectRatio, Qt.SmoothTransformation)
    return gray, thumbnail


def decode_file(path: Path) -> DecodeOutcome:
    """Keep partial diagnostics on failure; never add imports to generation history."""
    outcome = DecodeOutcome(EncodingLog())
    outcome.log.add('Imported image / source', str(Path(path)))
    try:
        gray, outcome.thumbnail = load_pixels(path)
        outcome.result = decode_pixels(gray, outcome.log)
    except (QRDecodeError, OSError, ValueError) as exc:
        outcome.error = str(exc)
        outcome.log.add("Result", f'ERROR: {exc}')
    return outcome
