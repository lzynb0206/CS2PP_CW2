"""Independent QR fixtures, image detection, BCH/RS recovery and corrupt input."""

import json
from pathlib import Path
import unittest

import numpy as np
from reedsolo import RSCodec

from qr_app.core.decoder import QRDecodeError, decode_matrix
from qr_app.core.detection import decode_pixels
from qr_app.core.encoder import data_positions, format_bits, format_positions, function_patterns
from qr_app.core.masking import apply_mask

ROOT = Path(__file__).resolve().parents[1]
MASKS = json.loads((ROOT / "tests/mask_reference.json").read_text())["cases"]
EXTRA = {case["name"]: case for case in json.loads((ROOT / "tests/decode_reference.json").read_text())["cases"]}


def grid(case):
    return np.array([[int(value) for value in row] for row in case["matrix"]], dtype=np.uint8)


def raster(matrix, scale=5, margin=4):
    return np.repeat(np.repeat((1 - np.pad(matrix, margin)) * 255, scale, axis=0), scale, axis=1)


def changed_codewords(matrix, changes):
    """Damage separate byte symbols while leaving finder/format cells untouched."""
    output = matrix.copy()
    _, reserved = function_patterns()
    positions = list(data_positions(reserved))
    for index, value in changes.items():
        for bit in range(8):
            row, col = positions[index * 8 + bit]
            output[row, col] ^= (value >> (7 - bit)) & 1
    return output


class DecoderTests(unittest.TestCase):
    def setUp(self):
        self.matrix = grid(MASKS[0]["candidates"][3])

    def test_independent_forty_symbols_all_masks_and_rotations(self):
        for case in MASKS:
            for candidate in case["candidates"]:
                source = grid(candidate)
                original = source.copy()
                for turns in range(4):
                    with self.subTest(text=case["text"], mask=candidate["mask"], turns=turns):
                        result = decode_pixels(np.rot90(raster(source, scale=3), turns))
                        self.assertEqual(result.text, case["text"])
                        self.assertEqual(result.mask, candidate["mask"])
                        self.assertEqual(result.corrected_positions, ())
                        self.assertEqual(result.format_distances, (0, 0))
                np.testing.assert_array_equal(source, original)

    def test_minimum_pixels_offsets_non_square_canvas_and_gray(self):
        for scale in (1, 2, 7, 16):
            pixels = raster(self.matrix, scale=scale, margin=0)
            pixels = np.pad(pixels, ((9, 17), (23, 2)), constant_values=255)
            pixels = np.where(pixels < 128, 30, 215).astype(np.uint8)
            self.assertEqual(decode_pixels(pixels).text, "known")

    def test_control_bytes_and_multiple_byte_segments(self):
        for name in ("controls", "two_segments"):
            result = decode_pixels(raster(grid(EXTRA[name])))
            self.assertEqual(result.text, EXTRA[name]["text"])
            self.assertEqual(result.payload, EXTRA[name]["text"].encode("latin-1"))

    def test_reed_solomon_repairs_one_two_and_three_codewords(self):
        for count in (1, 2, 3):
            changes = dict(list({0: 0x81, 8: 0x42, 25: 0xFF}.items())[:count])
            result = decode_pixels(raster(changed_codewords(self.matrix, changes)))
            self.assertEqual(result.text, "known")
            self.assertEqual(result.corrected_positions, tuple(sorted(changes)))
            self.assertIn(f"repaired {count}", result.log.text())

    def test_four_selected_codeword_errors_rejected(self):
        # A specific uncorrectable example; RS cannot detect every beyond-bound corruption.
        broken = changed_codewords(self.matrix, {0: 0x81, 8: 0x42, 13: 0x34, 25: 0xFF})
        with self.assertRaisesRegex(QRDecodeError, "纠错失败"):
            decode_pixels(raster(broken))

    def test_bch_repairs_both_format_copies(self):
        broken = self.matrix.copy()
        for positions in format_positions():
            for index in (0, 5, 14):
                broken[positions[index]] ^= 1
        result = decode_pixels(raster(broken))
        self.assertEqual(result.text, "known")
        self.assertEqual(result.mask, 3)
        self.assertEqual(result.format_distances, (3, 3))

    def test_one_unreadable_format_copy_falls_back_to_other(self):
        invalid = next(value for value in range(32768) if all(
            (value ^ format_bits(level, mask)).bit_count() > 3 for level in "LMQH" for mask in range(8)))
        broken = self.matrix.copy()
        for bit, (row, col) in enumerate(format_positions()[0]):
            broken[row, col] = (invalid >> bit) & 1
        self.assertEqual(decode_matrix(broken).text, "known")
        for bit, (row, col) in enumerate(format_positions()[1]):
            broken[row, col] = (invalid >> bit) & 1
        with self.assertRaisesRegex(QRDecodeError, "格式信息无法恢复"):
            decode_matrix(broken)

    def test_conflicting_valid_format_copies_rejected(self):
        broken = self.matrix.copy()
        for bit, (row, col) in enumerate(format_positions()[0]):
            broken[row, col] = (format_bits("L", 4) >> bit) & 1
        with self.assertRaisesRegex(QRDecodeError, "互相矛盾"):
            decode_matrix(broken)

    def test_independent_supported_specs_and_unsupported_modes(self):
        for name in ("version_2", "ecc_M", "ecc_Q", "ecc_H"):
            result = decode_pixels(raster(grid(EXTRA[name])))
            self.assertEqual(result.text, "known")
            self.assertEqual((result.version, result.ecc_level), (EXTRA[name]["version"], EXTRA[name]["ecc"]))
        for name, message in (("version_3", "Version 3"),
                              ("numeric", "模式 0001"), ("alphanumeric", "模式 0010"), ("eci", "模式 0111")):
            with self.subTest(name=name), self.assertRaisesRegex(QRDecodeError, message):
                decode_pixels(raster(grid(EXTRA[name])))

    def test_valid_rs_but_malformed_count_terminator_or_padding(self):
        _, reserved = function_patterns()
        positions = list(data_positions(reserved))
        raw = apply_mask(self.matrix, reserved, 3)
        bits = "".join(str(raw[r, c]) for r, c in positions)
        data = bytes(int(bits[i:i + 8], 2) for i in range(0, 152, 8))
        for offset, value, message in ((0, 0x4F, "字符计数"), (6, data[6] ^ 1, "模式"), (18, 0, "填充码字")):
            invalid = bytearray(data)
            invalid[offset] = value
            complete = RSCodec(7).encode(invalid)
            replacement = raw.copy()
            encoded = "".join(f"{value:08b}" for value in complete)
            for (row, col), bit in zip(positions, encoded, strict=True):
                replacement[row, col] = int(bit)
            with self.subTest(offset=offset), self.assertRaisesRegex(QRDecodeError, message):
                decode_matrix(apply_mask(replacement, reserved, 3))

    def test_blank_random_inverted_mirrored_and_invalid_dimensions(self):
        for pixels in (np.full((100, 100), 255, dtype=np.uint8), np.zeros((21, 21)),
                       np.zeros((20, 21)), np.zeros((4097, 21)), np.zeros((21, 21, 3)),
                       np.full((21, 21), np.nan), np.full((21, 21), 300),
                       255 - raster(self.matrix), raster(self.matrix.T),
                       np.random.default_rng(41).integers(0, 256, size=(100, 100), dtype=np.uint8)):
            with self.subTest(shape=pixels.shape), self.assertRaises(QRDecodeError):
                decode_pixels(pixels)
        broken = self.matrix.copy()
        broken[6, 10] ^= 1
        with self.assertRaisesRegex(QRDecodeError, "时序"):
            decode_matrix(broken)

    def test_multiple_qr_codes_require_crop(self):
        pixels = np.concatenate([raster(self.matrix), raster(grid(MASKS[1]["candidates"][7]))], axis=1)
        with self.assertRaisesRegex(QRDecodeError, "多个二维码"):
            decode_pixels(pixels)
