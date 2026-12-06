"""Locate axis-aligned finder patterns and sample a QR grid using NumPy only.

Scope: a single well-formed QR, square modules, light background; right-angle
rotations accepted. No camera perspective correction or learned recognition.
"""

from itertools import combinations
import numpy as np

from qr_app.core.decoder import QRDecodeError, decode_matrix
from qr_app.core.encoder import EncodingLog, format_positions, function_patterns

MAX_SIDE = 4096
MAX_PIXELS = 16_000_000


def _runs(line):
    edges = np.r_[0, np.flatnonzero(line[1:] != line[:-1]) + 1, len(line)]
    return edges[:-1], np.diff(edges), line[edges[:-1]]


def _ratio(lengths):
    module = float(sum(lengths)) / 7
    tolerance = max(0.6, module * 0.4)
    return module if all(abs(float(n) - ratio * module) <= tolerance
                         for n, ratio in zip(lengths, (1, 1, 3, 1, 1), strict=True)) else None


def _sample(binary, xs, ys):
    """Vote over a small central patch to avoid antialiased module edges."""
    dx = max(0, int(abs(xs[1] - xs[0]) * 0.2))
    dy = max(0, int(abs(ys[1] - ys[0]) * 0.2))
    x = np.floor(xs + 0.5).astype(int)
    y = np.floor(ys + 0.5).astype(int)
    if x.min() - dx < 0 or y.min() - dy < 0 or x.max() + dx >= binary.shape[1] or y.max() + dy >= binary.shape[0]:
        return None
    # Nine samples cap work even for very large modules.
    votes = sum(binary[np.ix_(y + oy, x + ox)].astype(np.uint8)
                for oy in (-dy, 0, dy) for ox in (-dx, 0, dx))
    return (votes >= 5).astype(np.uint8)


def find_finders(binary):
    """Cross-check horizontal 1:1:3:1:1 runs vertically and verify all 7×7 cells."""
    finder = np.ones((7, 7), dtype=np.uint8)
    finder[1:6, 1:6] = 0
    finder[2:5, 2:5] = 1
    columns = {}
    confirmed = []
    for row in range(binary.shape[0]):
        starts, lengths, dark = _runs(binary[row])
        if len(lengths) < 5:
            continue
        windows = np.lib.stride_tricks.sliding_window_view(lengths, 5)
        modules = windows.sum(axis=1) / 7
        tolerances = np.maximum(0.6, modules * 0.4)
        matches = dark[:-4] & np.all(abs(windows - modules[:, None] * np.array([1, 1, 3, 1, 1])) <= tolerances[:, None], axis=1)
        for index in np.flatnonzero(matches):
            module = float(modules[index])
            x = float(starts[index + 2] + (lengths[index + 2] - 1) / 2)
            column = int(x + 0.5)
            if column not in columns:
                columns[column] = _runs(binary[:, column])
            vstarts, vlengths, vdark = columns[column]
            center = int(np.searchsorted(vstarts, row, side="right")) - 1
            if center < 2 or center + 2 >= len(vlengths) or not vdark[center]:
                continue
            vertical = _ratio(vlengths[center - 2:center + 3])
            if vertical is None or abs(vertical - module) > max(0.6, module * 0.2):
                continue
            y = float(vstarts[center] + (vlengths[center] - 1) / 2)
            if any(abs(x - cx) < module and abs(y - cy) < module for cx, cy, _ in confirmed):
                continue
            patch = _sample(binary, x + np.arange(-3, 4) * module,
                            y + np.arange(-3, 4) * vertical)
            if patch is not None and np.array_equal(patch, finder):
                confirmed.append((x, y, (module + vertical) / 2))
                if len(confirmed) > 24:
                    raise QRDecodeError('Too many candidate patterns in the image. Crop it to a single QR code.')
    return confirmed


def _grids(binary, finders):
    """Infer dimensions from three axis-aligned corner finders, without assuming V1."""
    seen = set()
    for points in combinations(finders, 3):
        x, y, scales = np.asarray(points).T
        scale = float(np.mean(scales))
        if max(scales) - min(scales) > max(0.6, scale * 0.2):
            continue
        spanx, spany = float(np.ptp(x)), float(np.ptp(y))
        if min(spanx, spany) < 10 * scale or abs(spanx - spany) > max(1.0, scale * 0.7):
            continue
        if any(min(abs(v - min(x)), abs(v - max(x))) > scale * 0.5 for v in x):
            continue
        if any(min(abs(v - min(y)), abs(v - max(y))) > scale * 0.5 for v in y):
            continue
        corners = {(int(vx > min(x) + spanx / 2), int(vy > min(y) + spany / 2)) for vx, vy in zip(x, y)}
        if len(corners) != 3:
            continue
        estimate = (spanx + spany) / (2 * scale) + 7
        version = round((estimate - 17) / 4)
        size = 17 + 4 * version
        if not 1 <= version <= 40 or abs(estimate - size) > 0.7:
            continue
        key = (round(min(x), 1), round(min(y), 1), round(spanx, 1), round(spany, 1))
        if key in seen:
            continue
        seen.add(key)
        xs = min(x) + (np.arange(size) - 3) * spanx / (size - 7)
        ys = min(y) + (np.arange(size) - 3) * spany / (size - 7)
        matrix = _sample(binary, xs, ys)
        if matrix is not None:
            yield version, matrix, key


def decode_pixels(gray: np.ndarray, log: EncodingLog | None = None):
    """Decode a 0..255 grayscale raster, keeping a trace even on failure."""
    log = log if log is not None else EncodingLog()
    gray = np.asarray(gray)
    if gray.ndim != 2 or min(gray.shape) < 21 or max(gray.shape) > MAX_SIDE or gray.size > MAX_PIXELS:
        raise QRDecodeError('Unsupported image dimensions: at least 21 × 21, no side above 4096, and no more than 16 million pixels.')
    if not np.isfinite(gray).all() or gray.min() < 0 or gray.max() > 255:
        raise QRDecodeError('Image pixels must be finite greyscale values from 0 to 255.')
    low, high = float(gray.min()), float(gray.max())
    if high - low < 32:
        raise QRDecodeError('The image is blank or has insufficient contrast. No readable QR code was found.')
    threshold = (low + high) / 2
    binary = gray < threshold
    log.add('Image threshold', f"{gray.shape[1]} × {gray.shape[0]} pixels; threshold {threshold:.2f}; dark = 1")
    finders = find_finders(binary)
    log.add('Finder centres', str(finders))
    results, failures, unsupported = [], [], []
    for version, matrix, bounds in _grids(binary, finders):
        if version not in (1, 2):
            unsupported.append(version)
            continue
        # For Version 2, the alignment pattern is also part of the fixed geometry.
        fixed, reserved = function_patterns(version)
        constant = reserved.copy()
        for copy in format_positions(version):
            for row, col in copy:
                constant[row, col] = False
        for turns in range(4):
            upright = np.rot90(matrix, turns)
            if np.any(upright[constant] != fixed[constant]):
                continue
            attempt = EncodingLog()
            attempt.add('Grid and orientation', f"Version {version}; {matrix.shape[0]} × {matrix.shape[0]}; rotation CCW {turns * 90}°; finder bounds {bounds}")
            try:
                results.append(decode_matrix(upright, attempt))
            except QRDecodeError as exc:
                failures.append((exc, attempt))
            break
    if len(results) > 1:
        raise QRDecodeError('Multiple QR codes detected. Crop to a single code and import it again.')
    if results:
        result = results[0]
        log.entries.extend(result.log.entries)
        result.log = log
        return result
    if failures:
        error, attempt = failures[0]
        log.entries.extend(attempt.entries)
        raise error
    if unsupported:
        raise QRDecodeError(f'Detected a Version {unsupported[0]} grid. Only the implemented Version 1/2 codes are supported.')
    raise QRDecodeError('No complete Version 1/2 grid found. Use a single front-facing black-and-white QR code with intact finder patterns. Perspective, arbitrary rotation and mirrored images are unsupported.')
