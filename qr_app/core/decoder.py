"""Reverse the group's V1/V2 L/M/Q/H byte-mode QR format without a QR decoding library.

Format recovery uses BCH Hamming distance (up to three damaged bits per copy).
Only GF(256) Reed-Solomon arithmetic is delegated to the existing reedsolo.
"""

from dataclasses import dataclass
import numpy as np
from reedsolo import ReedSolomonError

from qr_app.core.encoder import (
    EncodingLog, data_positions, format_bits, format_positions, function_patterns,
    matrix_text,
)
from qr_app.core.masking import apply_mask
from qr_app.core.specification import specification
from qr_app.core.codewords import recover_blocks


class QRDecodeError(ValueError):
    """Unreadable image, corrupt data, or a QR specification outside our scope."""


@dataclass
class DecodeResult:
    text: str
    payload: bytes
    matrix: np.ndarray
    mask: int
    corrected_positions: tuple[int, ...]
    format_distances: tuple[int, int]
    log: EncodingLog
    version: int = 1
    ecc_level: str = "L"


def read_format(matrix: np.ndarray, log: EncodingLog) -> tuple[str, int, tuple[int, int]]:
    """Independently recover both copies; reject two valid but conflicting headers."""
    copies = [sum(int(matrix[r, c]) << i for i, (r, c) in enumerate(positions))
              for positions in format_positions((matrix.shape[0] - 17) // 4)]
    log.add('Format copies', " / ".join(f"{value:015b}" for value in copies))
    recovered = []
    for value in copies:
        candidates = [(level, mask) for level in "LMQH" for mask in range(8)
                      if (value ^ format_bits(level, mask)).bit_count() <= 3]
        recovered.append(candidates[0] if len(candidates) == 1 else None)
    valid = {item for item in recovered if item is not None}
    if not valid:
        raise QRDecodeError('Cannot recover format information: both copies exceed the correction limit.')
    if len(valid) != 1:
        raise QRDecodeError('The two format copies conflict; the error correction level and mask cannot be determined reliably.')
    level, mask = valid.pop()
    expected = format_bits(level, mask)
    distances = tuple((value ^ expected).bit_count() for value in copies)
    log.add('Format recovery / BCH', f'ECC {level}; mask {mask}; format bit differences {distances}')
    return level, mask, distances


def parse_payload(data: bytes, log: EncodingLog) -> bytes:
    """Parse byte segments, preserving all bytes, and validate terminator/padding."""
    bits = "".join(f"{value:08b}" for value in data)
    position = 0
    segments = []
    while len(bits) - position >= 4:
        mode = int(bits[position:position + 4], 2)
        position += 4
        if mode == 0:
            break
        if mode != 4:
            raise QRDecodeError(f'Unsupported encoding mode {mode:04b}. Only Byte mode 0100 is supported (ISO-8859-1, no ECI).')
        if len(bits) - position < 8:
            raise QRDecodeError('Incomplete data: missing the Byte mode character count.')
        count = int(bits[position:position + 8], 2)
        position += 8
        if count * 8 > len(bits) - position:
            raise QRDecodeError('Incomplete data: the character count exceeds the available data bits.')
        segment = bytes(int(bits[i:i + 8], 2) for i in range(position, position + count * 8, 8))
        position += count * 8
        segments.append(segment)
        log.add(f'Byte segment {len(segments)}', f"{count} bytes; hex: {segment.hex(' ')}")
    # After a terminator (or a short final terminator), align to a codeword.
    aligned = (position + 7) // 8 * 8
    if any(bit != "0" for bit in bits[position:aligned]):
        raise QRDecodeError('The terminator or byte-alignment padding is damaged.')
    padding = data[aligned // 8:]
    if any(value != (0xEC, 0x11)[index % 2] for index, value in enumerate(padding)):
        raise QRDecodeError('Padding codewords do not follow the alternating QR EC/11 rule.')
    if not segments:
        raise QRDecodeError('No supported Byte segment was found.')
    return b"".join(segments)


def decode_matrix(matrix: np.ndarray, log: EncodingLog | None = None) -> DecodeResult:
    """Decode an upright 21×21 or 25×25 module grid. Input is never modified."""
    log = log if log is not None else EncodingLog()
    matrix = np.asarray(matrix)
    if matrix.shape not in ((21, 21), (25, 25)) or not np.isin(matrix, [0, 1]).all():
        raise QRDecodeError('Only Version 1/2 monochrome module matrices (21 × 21 / 25 × 25) are supported.')
    matrix = matrix.astype(np.uint8, copy=True)
    version = (matrix.shape[0] - 17) // 4
    fixed, reserved = function_patterns(version)
    constant = reserved.copy()
    for copy in format_positions(version):
        for row, col in copy:
            constant[row, col] = False
    if np.any(matrix[constant] != fixed[constant]):
        raise QRDecodeError('Finder, separator, alignment or timing patterns are damaged. Use a clear, front-facing image with square modules.')
    log.add('Sampled matrix', matrix_text(matrix))
    level, mask, distances = read_format(matrix, log)
    spec = specification(version, level)
    log.add('Detected specification', spec.describe())
    unmasked = apply_mask(matrix, reserved, mask)
    log.add('Unmasked data', matrix_text(unmasked))
    bits = "".join(str(int(unmasked[r, c])) for r, c in data_positions(reserved))
    payload_bits = bits[:spec.total_codewords * 8]
    remainder = bits[spec.total_codewords * 8:]
    log.add('Remainder bits', remainder)
    if remainder != "0" * spec.remainder_bits:
        raise QRDecodeError('Damaged remainder bits: they must all be 0 after unmasking.')
    received = bytes(int(payload_bits[i:i + 8], 2) for i in range(0, len(payload_bits), 8))
    log.add(f'Extracted data / {spec.total_codewords} codewords', f"{payload_bits}\nhex: {received.hex(' ')}")
    try:
        data, corrected, reports = recover_blocks(received, spec)
    except ReedSolomonError as exc:
        raise QRDecodeError('Reed–Solomon correction failed: excessive damage or an inaccurate grid.') from exc
    log.add('Reed–Solomon correction', f"{spec.data_codewords} data + {spec.ecc_codewords} ECC; "
            f"repaired {len(corrected)} codewords; positions (0-based stream): {corrected}")
    log.add('Deinterleaved blocks', str(reports))
    log.add('Corrected data codewords', bytes(data).hex(" "))
    payload = parse_payload(bytes(data), log)
    text = payload.decode("iso-8859-1")
    log.add('Decoded text / repr', repr(text))
    log.add("Result", "SUCCESS")
    return DecodeResult(text, payload, matrix, mask, corrected, distances, log, version, level)
