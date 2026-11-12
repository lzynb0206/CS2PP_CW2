"""Eight QR masks and four penalty components, implemented with numpy/stdlib.

Formula reference: https://www.thonky.com/qr-code-tutorial/mask-patterns
Scoring convention follows the run-ratio/border interpretation documented by
Project Nayuki (https://www.nayuki.io/page/qr-code-generator-library): N3 counts
scaled 1:1:3:1:1 patterns, with the exterior treated as light; N4 expands the
inclusive 45–55% band in 5 percentage-point steps. No QR library is imported.
"""

from dataclasses import asdict, dataclass
from itertools import groupby

import numpy as np


@dataclass(frozen=True)
class MaskScore:
    mask: int
    n1: int
    n2: int
    n3: int
    n4: int

    @property
    def total(self) -> int:
        return self.n1 + self.n2 + self.n3 + self.n4

    def as_dict(self) -> dict:
        return {**asdict(self), "total": self.total}


def mask_pattern(shape: tuple[int, int], mask: int) -> np.ndarray:
    if type(mask) is not int or not 0 <= mask <= 7:
        raise ValueError("Mask must be an integer from 0 to 7.")
    row, col = np.indices(shape)
    product = row * col
    return (
        (row + col) % 2 == 0,
        row % 2 == 0,
        col % 3 == 0,
        (row + col) % 3 == 0,
        (row // 2 + col // 3) % 2 == 0,
        product % 2 + product % 3 == 0,
        (product % 2 + product % 3) % 2 == 0,
        ((row + col) % 2 + product % 3) % 2 == 0,
    )[mask]


def apply_mask(matrix: np.ndarray, reserved: np.ndarray, mask: int) -> np.ndarray:
    """Return a fresh matrix; never toggle function/format cells or mutate input."""
    if matrix.shape != reserved.shape or reserved.dtype != bool:
        raise ValueError("Reserved cells must be a matching boolean matrix.")
    result = matrix.copy()
    result[mask_pattern(matrix.shape, mask) & ~reserved] ^= 1
    return result


def line_penalties(line) -> tuple[int, int]:
    values = [int(value) for value in line]
    runs = [(color, len(list(group))) for color, group in groupby(values)]
    n1 = sum(length - 2 for _, length in runs if length >= 5)
    # Padding is used only for N3, not for N1, N2 or the dark proportion.
    padded = [0] * len(values) + values + [0] * len(values)
    runs = [(color, len(list(group))) for color, group in groupby(padded)]
    n3 = 0
    for start in range(1, len(runs) - 5):
        if runs[start][0] != 1:
            continue
        lengths = [length for _, length in runs[start:start + 5]]
        unit = lengths[0]
        if lengths != [unit, unit, 3 * unit, unit, unit]:
            continue
        before, after = runs[start - 1][1], runs[start + 5][1]
        if before >= 4 * unit and after >= unit:
            n3 += 40
        if after >= 4 * unit and before >= unit:
            n3 += 40
    return n1, n3


def score_matrix(matrix: np.ndarray, mask: int = 0) -> MaskScore:
    """Evaluate all modules after format bits are written (without rendered border)."""
    if matrix.ndim != 2 or matrix.size == 0 or not np.isin(matrix, (0, 1)).all():
        raise ValueError("Expected a non-empty binary matrix.")
    n1 = n3 = 0
    for lines in (matrix, matrix.T):
        for line in lines:
            runs, finders = line_penalties(line)
            n1 += runs
            n3 += finders
    squares = ((matrix[:-1, :-1] == matrix[1:, :-1])
               & (matrix[:-1, :-1] == matrix[:-1, 1:])
               & (matrix[:-1, :-1] == matrix[1:, 1:]))
    n2 = 3 * int(squares.sum())
    # Smallest k whose [45-5k, 55+5k]% band contains the dark proportion.
    total, dark = matrix.size, int(matrix.sum())
    deviation = abs(20 * dark - 10 * total)
    n4 = 10 * max(0, (deviation + total - 1) // total - 1)
    return MaskScore(mask, n1, n2, n3, n4)


def best_mask(scores) -> int:
    return min(scores, key=lambda score: (score.total, score.mask)).mask
