"""Exercise detection, format validation and codeword recovery separately."""

import unittest

import numpy as np

from qr_app.core.decoder import QRDecodeError, decode_matrix, read_format
from qr_app.core.detection import decode_pixels
from qr_app.core.encoder import EncodingLog, format_positions, generate_qr


class DecodingTests(unittest.TestCase):
    def setUp(self):
        self.matrix = generate_qr("known", version=1, ecc_level="L", mask=0).matrix

    def test_rotated_pixels_preserve_text_and_format(self):
        # A white border and six pixels per module simulate an exported image.
        gray = np.pad((1 - self.matrix) * 255, 4, constant_values=255)
        image = gray.repeat(6, axis=0).repeat(6, axis=1)
        for turns in range(4):
            with self.subTest(turns=turns):
                result = decode_pixels(np.rot90(image, turns))
                self.assertEqual(result.text, "known")
                self.assertEqual((result.version, result.ecc_level, result.mask), (1, "L", 0))

    def test_conflicting_valid_format_copies_are_rejected(self):
        other = generate_qr("known", version=1, ecc_level="M", mask=3).matrix
        for cell in format_positions(1)[1]:
            self.matrix[cell] = other[cell]
        with self.assertRaisesRegex(QRDecodeError, "conflict"):
            read_format(self.matrix, EncodingLog())

    def test_three_corrupted_codewords_are_repaired(self):
        # The first three codewords start four rows apart in the rightmost pair.
        self.matrix[[20, 16, 12], 20] ^= 1
        result = decode_matrix(self.matrix)
        self.assertEqual(result.corrected_positions, (0, 1, 2))
        self.assertEqual(result.text, "known")
