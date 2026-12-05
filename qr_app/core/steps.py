"""Read-only visual snapshots of the real encoder, independent of Qt.

Codex-assisted slideshow enhancement. Snapshots copy matrices so that later
placement/masking and the viewer cannot alter an earlier encoding stage.
"""

from dataclasses import dataclass

import numpy as np

from qr_app.core.masking import MaskScore


def snapshot(matrix):
    if matrix is None:
        return None
    result = matrix.copy()
    result.setflags(write=False)
    return result


@dataclass(frozen=True)
class EncodingStep:
    key: str
    title: str
    description: str
    kind: str
    values: tuple[int, ...] = ()
    groups: tuple[tuple[str, int], ...] = ()
    matrix: np.ndarray | None = None
    pending: np.ndarray | None = None
    highlighted: np.ndarray | None = None
    path: tuple[tuple[int, int], ...] = ()
    candidates: tuple[np.ndarray, ...] = ()
    scores: tuple[MaskScore, ...] = ()
    selected: int | None = None
    best: int | None = None

    def __post_init__(self):
        for name in ("matrix", "pending", "highlighted"):
            object.__setattr__(self, name, snapshot(getattr(self, name)))
        object.__setattr__(self, "candidates", tuple(snapshot(item) for item in self.candidates))
