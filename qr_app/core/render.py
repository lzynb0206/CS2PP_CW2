"""Render binary modules with matplotlib, preserving a four-module quiet zone."""

from io import BytesIO

import numpy as np
from matplotlib import image as mpl_image
from qr_app.core.appearance import Appearance, rgb


def png_bytes(matrix: np.ndarray, scale: int = 16, *, appearance: Appearance | None = None) -> bytes:
    """Return an opaque lossless PNG; never modify the encoded matrix or quiet zone."""
    # Codex-assisted version/ECC extension; both versions retain square modules.
    if matrix.shape not in ((21, 21), (25, 25)) or not np.isin(matrix, (0, 1)).all():
        raise ValueError("Expected a binary 21 x 21 or 25 x 25 QR matrix.")
    style = appearance or Appearance(scale=scale)
    style.validate()
    margin = style.quiet_zone + (2 if style.frame else 0)
    bordered = np.pad(matrix, margin, constant_values=0)
    if style.frame:
        bordered[0, :] = bordered[-1, :] = 1
        bordered[:, 0] = bordered[:, -1] = 1
    pixels = np.repeat(np.repeat(bordered, style.scale, axis=0), style.scale, axis=1)
    output = BytesIO()
    if style.foreground.lower() == "#000000" and style.background.lower() == "#ffffff":
        # Retain the original byte-identical default output and coursework fixtures.
        mpl_image.imsave(output, pixels, cmap="gray_r", vmin=0, vmax=1, format="png")
    else:
        palette = np.array([rgb(style.background), rgb(style.foreground)], dtype=np.uint8)
        mpl_image.imsave(output, palette[pixels.astype(int)], format="png")
    return output.getvalue()
