"""Render binary modules with matplotlib, preserving a four-module quiet zone."""

from io import BytesIO
from pathlib import Path

import numpy as np
from matplotlib import image as mpl_image


def png_bytes(matrix: np.ndarray, scale: int = 16) -> bytes:
    """Return a lossless PNG with square pixels, no interpolation, and white border."""
    if matrix.shape != (21, 21) or not np.isin(matrix, (0, 1)).all():
        raise ValueError("Expected a binary 21 x 21 Version 1 matrix.")
    if type(scale) is not int or not 1 <= scale <= 64:
        raise ValueError("Scale must be an integer from 1 to 64.")
    bordered = np.pad(matrix, 4, constant_values=0)
    pixels = np.repeat(np.repeat(bordered, scale, axis=0), scale, axis=1)
    output = BytesIO()
    mpl_image.imsave(output, pixels, cmap="gray_r", vmin=0, vmax=1, format="png")
    return output.getvalue()


def save_png(matrix: np.ndarray, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(png_bytes(matrix))
