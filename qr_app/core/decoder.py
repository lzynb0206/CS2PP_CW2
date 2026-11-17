"""Reverse the group's V1/V2 L/M/Q/H byte-mode QR format without a QR decoding library.

Format recovery uses BCH Hamming distance (up to three damaged bits per copy).
Only GF(256) Reed-Solomon arithmetic is delegated to the existing reedsolo.
References and scope: docs/decoding.md. Implementation: Codex-assisted extension.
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
from qr_app.i18n import message as tr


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
    log.add(tr('两份格式信息 / Format copies'), " / ".join(f"{value:015b}" for value in copies))
    recovered = []
    for value in copies:
        candidates = [(level, mask) for level in "LMQH" for mask in range(8)
                      if (value ^ format_bits(level, mask)).bit_count() <= 3]
        recovered.append(candidates[0] if len(candidates) == 1 else None)
    valid = {item for item in recovered if item is not None}
    if not valid:
        raise QRDecodeError(tr('格式信息无法恢复：两份格式位均超出可纠正范围。'))
    if len(valid) != 1:
        raise QRDecodeError(tr('两份格式信息互相矛盾，无法可靠确定纠错等级和掩码。'))
    level, mask = valid.pop()
    expected = format_bits(level, mask)
    distances = tuple((value ^ expected).bit_count() for value in copies)
    log.add(tr('格式恢复 / BCH'), tr('ECC {p0}; mask {p1}; 两份格式位差异数 {p2}', p0=level, p1=mask, p2=distances))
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
            raise QRDecodeError(tr('不支持编码模式 {p0:04b}；当前支持 Byte 模式 0100（ISO-8859-1，无 ECI）。', p0=mode))
        if len(bits) - position < 8:
            raise QRDecodeError(tr('数据不完整：缺少 Byte 模式的字符计数。'))
        count = int(bits[position:position + 8], 2)
        position += 8
        if count * 8 > len(bits) - position:
            raise QRDecodeError(tr('数据不完整：字符计数超过可用数据位。'))
        segment = bytes(int(bits[i:i + 8], 2) for i in range(position, position + count * 8, 8))
        position += count * 8
        segments.append(segment)
        log.add(tr('Byte 段 {p0}', p0=len(segments)), f"{count} bytes; hex: {segment.hex(' ')}")
    # After a terminator (or a short final terminator), align to a codeword.
    aligned = (position + 7) // 8 * 8
    if any(bit != "0" for bit in bits[position:aligned]):
        raise QRDecodeError(tr('终止符或字节对齐填充损坏。'))
    padding = data[aligned // 8:]
    if any(value != (0xEC, 0x11)[index % 2] for index, value in enumerate(padding)):
        raise QRDecodeError(tr('填充码字不符合 QR 的 EC/11 交替规则。'))
    if not segments:
        raise QRDecodeError(tr('未找到受支持的 Byte 编码段。'))
    return b"".join(segments)


def decode_matrix(matrix: np.ndarray, log: EncodingLog | None = None) -> DecodeResult:
    """Decode an upright 21×21 or 25×25 module grid. Input is never modified."""
    log = log if log is not None else EncodingLog()
    matrix = np.asarray(matrix)
    if matrix.shape not in ((21, 21), (25, 25)) or not np.isin(matrix, [0, 1]).all():
        raise QRDecodeError(tr('当前支持 Version 1/2 的 21 × 21 / 25 × 25 黑白模块矩阵。'))
    matrix = matrix.astype(np.uint8, copy=True)
    version = (matrix.shape[0] - 17) // 4
    fixed, reserved = function_patterns(version)
    constant = reserved.copy()
    for copy in format_positions(version):
        for row, col in copy:
            constant[row, col] = False
    if np.any(matrix[constant] != fixed[constant]):
        raise QRDecodeError(tr('定位图案、分隔线、校正图案或时序图案损坏；请使用正视、方形模块的清晰图片。'))
    log.add(tr('识别模块 / Sampled matrix'), matrix_text(matrix))
    level, mask, distances = read_format(matrix, log)
    spec = specification(version, level)
    log.add(tr('识别规格 / Specification'), spec.describe())
    unmasked = apply_mask(matrix, reserved, mask)
    log.add(tr('撤销掩码 / Unmasked data'), matrix_text(unmasked))
    bits = "".join(str(int(unmasked[r, c])) for r, c in data_positions(reserved))
    payload_bits = bits[:spec.total_codewords * 8]
    remainder = bits[spec.total_codewords * 8:]
    log.add(tr('余数位 / Remainder bits'), remainder)
    if remainder != "0" * spec.remainder_bits:
        raise QRDecodeError(tr('余数位损坏；反掩码后应全为 0。'))
    received = bytes(int(payload_bits[i:i + 8], 2) for i in range(0, len(payload_bits), 8))
    log.add(tr('提取数据 / {p0} codewords', p0=spec.total_codewords), f"{payload_bits}\nhex: {received.hex(' ')}")
    try:
        data, corrected, reports = recover_blocks(received, spec)
    except ReedSolomonError as exc:
        raise QRDecodeError(tr('Reed–Solomon 纠错失败：数据损坏过多或网格识别不准确。')) from exc
    log.add(tr('Reed–Solomon 纠错'), f"{spec.data_codewords} data + {spec.ecc_codewords} ECC; "
            f"repaired {len(corrected)} codewords; positions (0-based stream): {corrected}")
    log.add(tr('解交织与分块 / Blocks'), str(reports))
    log.add(tr('恢复后的数据码字 / Corrected data'), bytes(data).hex(" "))
    payload = parse_payload(bytes(data), log)
    text = payload.decode("iso-8859-1")
    log.add(tr('解码原文 / Text repr'), repr(text))
    log.add("Result", "SUCCESS")
    return DecodeResult(text, payload, matrix, mask, corrected, distances, log, version, level)
