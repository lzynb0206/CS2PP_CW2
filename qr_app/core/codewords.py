"""Reed-Solomon block encoding/interleaving and the exact inverse for V1/V2.

Codex-assisted version/ECC extension; QR arithmetic uses existing reedsolo.
Indices returned by recovery refer to the original interleaved stream.
"""

from itertools import zip_longest

from reedsolo import RSCodec, ReedSolomonError

from qr_app.core.specification import QRSpecification


def _codec(spec):
    return RSCodec(spec.ecc_per_block, nsize=255, fcr=0, prim=0x11D, generator=2)


def interleave(blocks):
    return bytes(value for column in zip_longest(*blocks) for value in column if value is not None)


def encode_blocks(data: bytes, spec: QRSpecification):
    if len(data) != spec.data_codewords:
        raise ValueError("Data length does not match the selected QR specification.")
    offset, data_blocks, ecc_blocks = 0, [], []
    codec = _codec(spec)
    for length in spec.data_blocks:
        block = bytes(data[offset:offset + length])
        encoded = bytes(codec.encode(block))
        data_blocks.append(block)
        ecc_blocks.append(encoded[length:])
        offset += length
    stream = interleave(data_blocks) + interleave(ecc_blocks)
    return stream, tuple(data_blocks), tuple(ecc_blocks)


def block_stream_indices(spec: QRSpecification):
    """Map each block's data/ECC symbols to their indices in the QR stream."""
    indices = [[] for _ in spec.data_blocks]
    position = 0
    for column in range(max(spec.data_blocks)):
        for index, length in enumerate(spec.data_blocks):
            if column < length:
                indices[index].append(position)
                position += 1
    for column in range(spec.ecc_per_block):
        for block in indices:
            block.append(position)
            position += 1
    return tuple(tuple(block) for block in indices)


def recover_blocks(stream: bytes, spec: QRSpecification):
    if len(stream) != spec.total_codewords:
        raise ValueError("Codeword count does not match the selected QR specification.")
    codec = _codec(spec)
    data, corrected, reports = bytearray(), [], []
    for index, positions in enumerate(block_stream_indices(spec)):
        received = bytes(stream[position] for position in positions)
        decoded, repaired, errors = codec.decode(received)
        if len(errors) > spec.ecc_per_block // 2 or not all(codec.check(repaired)):
            raise ReedSolomonError("Corrected block failed verification.")
        repaired_indices = tuple(sorted(positions[int(error)] for error in errors))
        corrected.extend(repaired_indices)
        data.extend(decoded)
        reports.append((index, repaired_indices))
    return bytes(data), tuple(sorted(corrected)), tuple(reports)
