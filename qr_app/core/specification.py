"""V1/V2 block parameters, byte capacities and selection policy.

Codex-assisted version/ECC extension. Parameters cross-checked with Project
Nayuki's official tables; independent fixtures verify all eight combinations.
"""

from dataclasses import dataclass

from qr_app.i18n import message as tr


class QRInputError(ValueError):
    """Input or requested settings cannot be represented by the supported QR spec."""


@dataclass(frozen=True)
class QRSpecification:
    version: int
    ecc_level: str
    data_blocks: tuple[int, ...]
    ecc_per_block: int

    @property
    def size(self):
        return 17 + 4 * self.version

    @property
    def data_codewords(self):
        return sum(self.data_blocks)

    @property
    def ecc_codewords(self):
        return len(self.data_blocks) * self.ecc_per_block

    @property
    def total_codewords(self):
        return self.data_codewords + self.ecc_codewords

    @property
    def capacity(self):
        # One byte segment: 4-bit mode + 8-bit byte count, then payload.
        return (self.data_codewords * 8 - 12) // 8

    @property
    def remainder_bits(self):
        return 0 if self.version == 1 else 7

    def describe(self):
        return (f"Version {self.version} | ECC {self.ecc_level} | {self.size} x {self.size} modules | "
                f"capacity {self.capacity} bytes | {self.data_codewords} data + {self.ecc_codewords} ECC | "
                f"blocks {self.data_blocks}, ECC per block {self.ecc_per_block} | remainder {self.remainder_bits} bits")


SPECS = {(version, level): QRSpecification(version, level, blocks, ecc)
         for version, level, blocks, ecc in (
             (1, "L", (19,), 7), (1, "M", (16,), 10),
             (1, "Q", (13,), 13), (1, "H", (9,), 17),
             (2, "L", (34,), 10), (2, "M", (28,), 16),
             (2, "Q", (22,), 22), (2, "H", (16,), 28),
         )}


def specification(version: int, ecc_level: str) -> QRSpecification:
    if type(version) is not int or version not in (1, 2) or ecc_level not in ("L", "M", "Q", "H"):
        raise QRInputError("QR version must be 1 or 2; ECC must be L/M/Q/H.")
    return SPECS[version, ecc_level]


def candidates(version: int | None = None, ecc_level: str | None = None):
    if version is not None and (type(version) is not int or version not in (1, 2)):
        raise QRInputError("QR version must be auto (None), 1 or 2.")
    if ecc_level is not None and ecc_level not in ("L", "M", "Q", "H"):
        raise QRInputError("ECC must be auto (None) or L/M/Q/H.")
    return tuple(SPECS[v, level] for v in ((1, 2) if version is None else (version,))
                 for level in ("LMQH" if ecc_level is None else (ecc_level,)))


def select_specification(byte_count: int, version: int | None = None,
                         ecc_level: str | None = None) -> QRSpecification:
    """Smallest permitted version, then lowest fitting ECC, as the brief requires.

    Since L has the largest capacity, automatic ECC resolves to L for all valid
    inputs in this scope. It intentionally does not 'boost' ECC to the strongest.
    Explicit version/ECC choices are never silently changed.
    """
    allowed = candidates(version, ecc_level)
    if type(byte_count) is not int or byte_count < 0:
        raise QRInputError("Byte count must be a non-negative integer.")
    for spec in allowed:
        if byte_count <= spec.capacity:
            return spec
    maximum = max(allowed, key=lambda item: item.capacity)
    choices = "; ".join(f"V{s.version}-{s.ecc_level}: {s.capacity}" for s in allowed)
    raise QRInputError(tr('容量不足 / Capacity exceeded: received {p0} bytes; selected options accept at most {p1} bytes ({p2}). 请缩短输入，或在允许范围内选择更高版本/更低纠错等级。', p0=byte_count, p1=maximum.capacity, p2=choices))
