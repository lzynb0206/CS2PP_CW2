"""Version 1/2 byte-mode QR encoding at L/M/Q/H, implemented without a QR library.

References: CS2PP_CW2.pdf pp. 3-4, 13 and Thonky's QR Code Tutorial:
https://www.thonky.com/qr-code-tutorial/
Only Reed-Solomon arithmetic is delegated to reedsolo, as required.
"""

from dataclasses import dataclass, field
import numpy as np

from qr_app.core.masking import MaskScore, apply_mask, best_mask, mask_pattern, score_matrix
from qr_app.core.specification import QRInputError, QRSpecification, specification, select_specification, candidates as specification_candidates
from qr_app.core.codewords import encode_blocks
from qr_app.core.steps import EncodingStep

DEMO_TEXTS = (
    "known",
    "We've succeeded!",
    "~¡256_-_aA&ñ",
    "From α to ɷ...",
    "Sugarplum_Fairy_Nightmare",
)


@dataclass
class EncodingLog:
    """Collect annotated steps, including partial work before a failure."""

    entries: list[str] = field(default_factory=list)
    steps: list[EncodingStep] = field(default_factory=list)

    def add(self, label: str, value: object) -> None:
        self.entries.append(f'[{label}]\n{value}')

    def message(self) -> str:
        return "\n\n".join(self.entries) + "\n"

    def text(self) -> str:
        return self.message()


@dataclass
class QRResult:
    matrix: np.ndarray
    data: bytes
    ecc: bytes
    log: EncodingLog
    mask: int
    best_mask: int
    mask_scores: tuple[MaskScore, ...]
    specification: QRSpecification
    codewords: bytes

    @property
    def version(self):
        return self.specification.version

    @property
    def ecc_level(self):
        return self.specification.ecc_level


def matrix_text(matrix: np.ndarray) -> str:
    """Display row-major modules: 0 is white and 1 is black."""
    return "\n".join(" ".join(str(int(bit)) for bit in row) for row in matrix)


def format_bits(level: str, mask: int) -> int:
    """Compute BCH(15,5) format information, then XOR the fixed format mask.

    https://www.thonky.com/qr-code-tutorial/format-version-information
    Supports all four ECC levels and all eight masks.
    """
    levels = {"L": 1, "M": 0, "Q": 3, "H": 2}
    if level not in levels or type(mask) is not int or not 0 <= mask <= 7:
        raise ValueError("Expected level L/M/Q/H and mask integer 0..7.")
    header = (levels[level] << 3) | mask
    remainder = header << 10
    generator = 0b10100110111
    while remainder.bit_length() >= generator.bit_length():
        remainder ^= generator << (remainder.bit_length() - generator.bit_length())
    return ((header << 10) | remainder) ^ 0b101010000010010


def format_positions(version: int = 1) -> tuple[list[tuple[int, int]], list[tuple[int, int]]]:
    """Return both copies' (row, column) positions, least-significant bit first."""
    size = specification(version, "L").size
    first = [(r, 8) for r in range(6)] + [(7, 8), (8, 8), (8, 7)]
    first += [(8, c) for c in range(5, -1, -1)]
    second = [(8, c) for c in range(size - 1, size - 9, -1)]
    second += [(r, 8) for r in range(size - 7, size)]
    return first, second


def function_patterns(version: int = 1) -> tuple[np.ndarray, np.ndarray]:
    """Construct fixed patterns and reserve format cells separately from data.

    Version 2 adds a 5x5 alignment pattern centered at (18, 18).
    Versions 1/2 have no separate version-information blocks.
    https://www.thonky.com/qr-code-tutorial/module-placement-matrix
    """
    size = specification(version, "L").size
    matrix = np.zeros((size, size), dtype=np.uint8)
    reserved = np.zeros((size, size), dtype=bool)
    for top, left in ((0, 0), (0, size - 7), (size - 7, 0)):
        for dr in range(-1, 8):
            for dc in range(-1, 8):
                row, col = top + dr, left + dc
                if 0 <= row < size and 0 <= col < size:
                    reserved[row, col] = True
                    if 0 <= dr < 7 and 0 <= dc < 7:
                        matrix[row, col] = int(
                            dr in (0, 6) or dc in (0, 6)
                            or (2 <= dr <= 4 and 2 <= dc <= 4)
                        )
    for i in range(8, size - 8):
        matrix[6, i] = matrix[i, 6] = int(i % 2 == 0)
        reserved[6, i] = reserved[i, 6] = True
    for positions in format_positions(version):
        for row, col in positions:
            reserved[row, col] = True
    matrix[size - 8, 8] = 1
    reserved[size - 8, 8] = True
    if version == 2:
        for row in range(16, 21):
            for col in range(16, 21):
                matrix[row, col] = int(max(abs(row - 18), abs(col - 18)) != 1)
                reserved[row, col] = True
    return matrix, reserved


def data_positions(reserved: np.ndarray):
    """Yield writable modules in the two-column zigzag, skipping timing column 6."""
    size = reserved.shape[0]
    right, upwards = size - 1, True
    while right > 0:
        if right == 6:
            right -= 1
        rows = range(size - 1, -1, -1) if upwards else range(size)
        for row in rows:
            for col in (right, right - 1):
                if not reserved[row, col]:
                    yield row, col
        upwards = not upwards
        right -= 2


def generate_qr(text: str, log: EncodingLog | None = None, *, mask: int | None = None,
                version: int | None = None, ecc_level: str | None = None) -> QRResult:
    """Encode one unmodified ISO-8859-1 string; reject unsupported data explicitly."""
    if log is None:
        log = EncodingLog()
    log.add("Specification", f"Version request: {version if version is not None else 'auto'} | "
            f"ECC request: {ecc_level or 'auto (lowest fitting level)'} | Byte mode 0100 | ISO-8859-1 | "
            f"Mask request: {'auto' if mask is None else mask}")
    log.add("Input (repr; whitespace is preserved)", repr(text))
    try:
        if mask is not None and (type(mask) is not int or not 0 <= mask <= 7):
            raise QRInputError("Mask must be auto (None) or an integer from 0 to 7.")
        allowed = specification_candidates(version, ecc_level)
        log.add("Available capacities (bytes)", "; ".join(f"V{s.version}-{s.ecc_level}: {s.capacity}" for s in allowed))
        if not isinstance(text, str):
            raise QRInputError("Input must be text.")
        if not text:
            raise QRInputError("Enter at least one character.")
        try:
            payload = text.encode("iso-8859-1", errors="strict")
        except UnicodeEncodeError as exc:
            prefix = text[:exc.start].encode("iso-8859-1")
            log.add("Encodable prefix bytes (hex)", prefix.hex(" "))
            raise QRInputError(
                f"Character {text[exc.start]!r} at position {exc.start + 1} "
                "is not supported by ISO-8859-1; input was not changed."
            ) from exc
        log.add("Payload bytes (decimal)", list(payload))
        log.add("Byte count", len(payload))
        payload_bits = "".join(f"{byte:08b}" for byte in payload)
        log.add("Payload bits", payload_bits)
        spec = select_specification(len(payload), version, ecc_level)
        # Capture actual stage values for the visual walkthrough, without
        # parsing log text or running a second generation/history request.
        log.steps.append(EncodingStep(
            "bytes", 'Text to bytes',
            f'ISO-8859-1 produces {len(payload)} bytes. Each tile shows a hexadecimal value and its 8 binary bits.',
            "bytes", values=tuple(payload)))
        log.add("Selected specification", spec.describe())
        log.add("Selection policy", "Smallest allowed version, then lowest fitting ECC (L, M, Q, H); manual choices are preserved.")
        log.add("Remaining byte capacity", spec.capacity - len(payload))
        mode, count = "0100", f"{len(payload):08b}"
        log.add("Mode and 8-bit byte count", f"{mode} {count}")
        bits = mode + count + payload_bits
        terminator = "0" * min(4, spec.data_codewords * 8 - len(bits))
        bits += terminator
        alignment = "0" * (-len(bits) % 8)
        bits += alignment
        log.add("Terminator and byte-boundary zero padding", repr((terminator, alignment)))
        data = bytearray(int(bits[i:i + 8], 2) for i in range(0, len(bits), 8))
        padding = []
        while len(data) < spec.data_codewords:
            pad = (0xEC, 0x11)[len(padding) % 2]
            data.append(pad)
            padding.append(pad)
        log.add("Alternating pad codewords", padding)
        log.add(f"{spec.data_codewords} data codewords (decimal)", list(data))
        log.add(f"{spec.data_codewords} data codewords (binary)", " ".join(f"{b:08b}" for b in data))
        log.steps.append(EncodingStep(
            "bits", 'Assemble data bits',
            f'Add mode 0100, the 8-bit length, payload and padding to form {spec.data_codewords} data codewords. Each row has 16 bits.',
            "bits", values=tuple(int(bit) for byte in data for bit in f"{byte:08b}"),
            groups=(('Mode', 4), ('Length', 8), ('Text', len(payload_bits)),
                    ('End / align', len(terminator) + len(alignment)), ('Padding', len(padding) * 8))))
        complete, data_blocks, ecc_blocks = encode_blocks(bytes(data), spec)
        for index, (block, ecc_block) in enumerate(zip(data_blocks, ecc_blocks, strict=True)):
            log.add(f"Reed-Solomon block {index} (data / ECC)", f"{list(block)} / {list(ecc_block)}")
        ecc = b"".join(ecc_blocks)
        log.steps.append(EncodingStep(
            "ecc", 'Add error correction',
            f'Reed–Solomon adds {spec.ecc_codewords} error-correction codewords to {spec.data_codewords} data codewords. Tiles show bytes in hexadecimal.',
            "codewords", values=tuple(complete),
            groups=(('Data', spec.data_codewords), ('ECC', spec.ecc_codewords))))
        log.add(f"{spec.ecc_codewords} Reed-Solomon ECC codewords (decimal; block order)", list(ecc))
        message = "".join(f"{byte:08b}" for byte in complete)
        log.add(f"Final {spec.total_codewords} codewords / {len(message)} bits (interleaved data then ECC)", message)
        message += "0" * spec.remainder_bits
        log.add("Remainder bits before masking", "0" * spec.remainder_bits)
        matrix, reserved = function_patterns(spec.version)
        positions = list(data_positions(reserved))
        if len(positions) != len(message):
            raise RuntimeError("Internal QR layout does not match the codewords plus remainder bits.")
        log.add("Reserved modules (1 = fixed/format; not masked)", matrix_text(reserved))
        log.add("Layout", f"{spec.size} x {spec.size}; alignment center: {'(18, 18)' if spec.version == 2 else 'none'}; dark module row {spec.size - 8}, col 8")
        format_cells = np.zeros_like(reserved)
        for copy in format_positions(spec.version):
            for row, col in copy:
                format_cells[row, col] = True
        log.steps.append(EncodingStep(
            "patterns", 'Draw fixed patterns',
            'V1 has three finder patterns, separators, timing patterns and a dark module. Gray cells await data or format bits.' if spec.version == 1 else
            'V2 also adds an alignment pattern near the lower right. Gray cells await data or format bits.',
            "matrix", matrix=matrix, pending=(~reserved | format_cells)))
        for (row, col), bit in zip(positions, message, strict=True):
            matrix[row, col] = int(bit)
        log.add("Before data masking (format cells still zero)", matrix_text(matrix))
        log.steps.append(EncodingStep(
            "placement", 'Place the encoded bits',
            f'Place {len(message)} bits in two-column zigzags from the lower right, skipping fixed patterns. The arrow shows the start.',
            "matrix", matrix=matrix, pending=format_cells, path=tuple(positions[:24])))
        candidates, scores = [], []
        for candidate_mask in range(8):
            candidate = apply_mask(matrix, reserved, candidate_mask)
            information = format_bits(spec.ecc_level, candidate_mask)
            for copy in format_positions(spec.version):
                for bit_index, (row, col) in enumerate(copy):
                    candidate[row, col] = (information >> bit_index) & 1
            candidates.append(candidate)
            scores.append(score_matrix(candidate, candidate_mask))
        best = best_mask(scores)
        selected = best if mask is None else mask
        log.steps.append(EncodingStep(
            "masks", 'Compare eight masks',
            f'Candidates include format bits. Add four penalties and choose the lowest total. Selected: {selected}; lowest: {best}.'
            if mask is None else f'Candidates include format bits. Manual choice: {selected}; lowest penalty: {best}. Your manual choice is preserved.',
            "masks", candidates=tuple(candidates), scores=tuple(scores), selected=selected, best=best))
        log.steps.append(EncodingStep(
            "mask", 'Apply the selected mask',
            f'Mask {selected} flips only data, error-correction and remainder bits. Dots mark flipped cells; fixed patterns stay unchanged.',
            "matrix", matrix=apply_mask(matrix, reserved, selected), pending=format_cells,
            highlighted=mask_pattern(matrix.shape, selected) & ~reserved))
        log.add("All mask penalties (format bits included)",
                "Mask | N1 runs | N2 squares | N3 finder-like | N4 balance | Total\n" +
                "\n".join(f"{s.mask:4} | {s.n1:7} | {s.n2:10} | {s.n3:14} | {s.n4:10} | {s.total}"
                          for s in scores))
        log.add("Mask selection", f"Mode: {'automatic' if mask is None else 'manual'}; selected: {selected}; "
                f"lowest-score mask: {best}; selected total: {scores[selected].total}; "
                "ties choose the lowest mask number. N3 includes scaled ratios and exterior light border.")
        log.add(f"Mask {selected} applied only to data/ECC cells",
                matrix_text(mask_pattern(matrix.shape, selected) & ~reserved))
        log.add("After data masking (format cells still zero)", matrix_text(apply_mask(matrix, reserved, selected)))
        matrix = candidates[selected]
        information = format_bits(spec.ecc_level, selected)
        log.add("Computed format bits, most significant first", f"{information:015b}")
        log.add("Final QR matrix: 0 white, 1 black", matrix_text(matrix))
        log.steps.append(EncodingStep(
            "final", 'Complete the QR code',
            f'Write format bits for the ECC level and mask, and keep a four-module quiet zone: V{spec.version} / {spec.ecc_level} / mask {selected}.',
            "matrix", matrix=matrix))
        log.add("Result", "SUCCESS")
        return QRResult(matrix, bytes(data), ecc, log, selected, best, tuple(scores), spec, complete)
    except QRInputError as exc:
        log.add("Result", f'ERROR: {exc}')
        raise
