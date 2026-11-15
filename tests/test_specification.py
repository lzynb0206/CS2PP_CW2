"""Independent matrices, capacities, layout, RS recovery and automatic selection."""

from io import BytesIO
import json
from pathlib import Path
import unittest

import numpy as np
from matplotlib.image import imread

from qr_app.core.codewords import block_stream_indices, interleave
from qr_app.core.decoder import QRDecodeError, decode_matrix
from qr_app.core.detection import decode_pixels
from qr_app.core.encoder import data_positions, format_bits, format_positions, function_patterns, generate_qr
from qr_app.core.masking import apply_mask
from qr_app.core.render import png_bytes
from qr_app.core.specification import QRInputError, SPECS, select_specification
from test_decoder import grid, raster

CASES = json.loads(Path(__file__).with_name("specification_reference.json").read_text())["cases"]


class SpecificationTests(unittest.TestCase):
    def test_all_eight_specs_match_128_independent_matrices_and_scores(self):
        for case in CASES:
            for candidate in case["candidates"]:
                with self.subTest(version=case["version"], ecc=case["ecc"], mask=candidate["mask"], size=len(case["text"])):
                    result = generate_qr(case["text"], version=case["version"], ecc_level=case["ecc"], mask=candidate["mask"])
                    np.testing.assert_array_equal(result.matrix, grid(candidate))
                    self.assertEqual(result.mask_scores[result.mask].total, candidate["total"])
                    self.assertEqual(result.specification.capacity, case["capacity"])
                    self.assertEqual(len(result.data), case["data_codewords"])
                    self.assertEqual(len(result.ecc), case["blocks"] * case["ecc_per_block"])
                    self.assertEqual(len(result.specification.data_blocks), case["blocks"])
            automatic = generate_qr(case["text"], version=case["version"], ecc_level=case["ecc"])
            self.assertEqual(automatic.mask, case["auto_mask"])

    def test_independent_images_decode_all_specs_masks_and_rotations(self):
        for case in CASES:
            for candidate in case["candidates"]:
                for turns in range(4):
                    with self.subTest(version=case["version"], ecc=case["ecc"], mask=candidate["mask"], turns=turns):
                        decoded = decode_pixels(np.rot90(raster(grid(candidate), scale=2), turns))
                        self.assertEqual(decoded.text, case["text"])
                        self.assertEqual((decoded.version, decoded.ecc_level, decoded.mask),
                                         (case["version"], case["ecc"], candidate["mask"]))

    def test_capacity_boundaries_and_manual_settings_are_respected(self):
        expected = {(1, "L"): 17, (1, "M"): 14, (1, "Q"): 11, (1, "H"): 7,
                    (2, "L"): 32, (2, "M"): 26, (2, "Q"): 20, (2, "H"): 14}
        for (version, level), limit in expected.items():
            self.assertEqual(SPECS[version, level].capacity, limit)
            result = generate_qr("x" * limit, version=version, ecc_level=level)
            self.assertEqual((result.version, result.ecc_level), (version, level))
            with self.assertRaisesRegex(QRInputError, f"at most {limit}"):
                generate_qr("x" * (limit + 1), version=version, ecc_level=level)

    def test_auto_selects_smallest_version_and_lowest_ecc(self):
        for count, version in ((1, 1), (7, 1), (17, 1), (18, 2), (32, 2)):
            result = generate_qr("a" * count)
            self.assertEqual((result.version, result.ecc_level), (version, "L"))
        for level, first, second in (("M", 14, 26), ("Q", 11, 20), ("H", 7, 14)):
            self.assertEqual(select_specification(first, ecc_level=level).version, 1)
            self.assertEqual(select_specification(first + 1, ecc_level=level).version, 2)
            self.assertEqual(select_specification(second, ecc_level=level).ecc_level, level)
            with self.assertRaises(QRInputError):
                select_specification(second + 1, ecc_level=level)
        self.assertEqual(select_specification(1, version=2).version, 2)
        self.assertEqual(select_specification(1, version=2).ecc_level, "L")
        with self.assertRaises(QRInputError):
            generate_qr("a" * 33)
        for version, level in ((True, "L"), (3, "L"), ("2", "L"), (1, "X"), (1, False)):
            with self.assertRaises(QRInputError):
                generate_qr("known", version=version, ecc_level=level)

    def test_alignment_pattern_reserved_cells_remainder_and_format(self):
        for version, size, cells in ((1, 21, 208), (2, 25, 359)):
            fixed, reserved = function_patterns(version)
            self.assertEqual(fixed.shape, (size, size))
            positions = list(data_positions(reserved))
            self.assertEqual(len(positions), cells)
            self.assertEqual(len(set(positions)), cells)
            self.assertEqual(fixed[size - 8, 8], 1)
            if version == 2:
                expected = np.ones((5, 5), dtype=np.uint8)
                expected[1:4, 1:4] = 0
                expected[2, 2] = 1
                np.testing.assert_array_equal(fixed[16:21, 16:21], expected)
                self.assertTrue(reserved[16:21, 16:21].all())
            for level in "LMQH":
                result = generate_qr("known", version=version, ecc_level=level, mask=5)
                for copy in format_positions(version):
                    value = sum(int(result.matrix[r, c]) << bit for bit, (r, c) in enumerate(copy))
                    self.assertEqual(value, format_bits(level, 5))
                raw = apply_mask(result.matrix, reserved, 5)
                bits = "".join(str(int(raw[r, c])) for r, c in positions)
                self.assertEqual(bytes(int(bits[i:i + 8], 2) for i in range(0, result.specification.total_codewords * 8, 8)), result.codewords)
                self.assertEqual(bits[result.specification.total_codewords * 8:], "0" * result.specification.remainder_bits)
        broken = generate_qr("known", version=2).matrix.copy()
        broken[positions[-1]] ^= 1
        with self.assertRaisesRegex(QRDecodeError, "余数位"):
            decode_matrix(broken)

    def test_reed_solomon_repair_limit_for_every_combination(self):
        for (version, level), spec in SPECS.items():
            matrix = generate_qr("known", version=version, ecc_level=level).matrix.copy()
            positions = list(data_positions(function_patterns(version)[1]))
            count = spec.ecc_per_block // 2
            damaged_indices = list(range(count - 1)) + [spec.total_codewords - 1]
            for index in damaged_indices:
                row, col = positions[index * 8]
                matrix[row, col] ^= 1
            result = decode_matrix(matrix)
            self.assertEqual(result.text, "known")
            self.assertEqual(result.corrected_positions, tuple(damaged_indices))
            self.assertEqual(block_stream_indices(spec), (tuple(range(spec.total_codewords)),))
        # Utility interleaves unequal blocks correctly; supported V1/V2 are all single block.
        self.assertEqual(interleave((b"ab", b"XYZ")), b"aXbYZ")

    def test_v2_render_uses_actual_matrix_size_and_exact_modules(self):
        from qr_app.core.appearance import Appearance
        style = Appearance(scale=8, quiet_zone=6, frame=True)
        matrix = generate_qr("a" * 32).matrix
        pixels = imread(BytesIO(png_bytes(matrix, appearance=style)), format="png")
        self.assertEqual(pixels.shape[:2], (style.pixels_for(25), style.pixels_for(25)))
        offset = (style.quiet_zone + 2) * style.scale + style.scale // 2
        sampled = pixels[offset:offset + 25 * 8:8, offset:offset + 25 * 8:8, 0] < 0.5
        np.testing.assert_array_equal(sampled, matrix)
        self.assertEqual(decode_pixels((pixels[:, :, 0] * 255).astype(np.uint8)).text, "a" * 32)
