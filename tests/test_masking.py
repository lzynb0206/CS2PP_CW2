"""Mask formula truth tables, individual penalty cases and independent QR fixtures."""

import json
from pathlib import Path
import tempfile
import unittest

import numpy as np

from qr_app.core.encoder import QRInputError, data_positions, format_bits, format_positions, function_patterns, generate_qr
from qr_app.core.masking import MaskScore, apply_mask, best_mask, line_penalties, mask_pattern, score_matrix
from qr_app.services.generation import generate
from qr_app.services.history import HistoryStore


class MaskingTests(unittest.TestCase):
    def test_formula_truth_tables_and_reserved_cells(self):
        # Expected rows manually evaluated from the published formulas.
        expected = [
            ["101010", "010101", "101010", "010101"],
            ["111111", "000000", "111111", "000000"],
            ["100100", "100100", "100100", "100100"],
            ["100100", "001001", "010010", "100100"],
            ["111000", "111000", "000111", "000111"],
            ["111111", "100000", "100100", "101010"],
            ["111111", "111000", "110110", "101010"],
            ["101010", "000111", "100011", "010101"],
        ]
        matrix, reserved = function_patterns()
        original = matrix.copy()
        for mask in range(8):
            with self.subTest(mask=mask):
                bits = mask_pattern((4, 6), mask)
                self.assertEqual(["".join(str(int(v)) for v in row) for row in bits], expected[mask])
                masked = apply_mask(matrix, reserved, mask)
                np.testing.assert_array_equal(masked[reserved], matrix[reserved])
                np.testing.assert_array_equal(apply_mask(masked, reserved, mask), original)
                np.testing.assert_array_equal(matrix, original)

    def test_n1_runs_and_n2_overlapping_squares(self):
        for length, expected in ((4, 0), (5, 3), (6, 4), (9, 7)):
            self.assertEqual(line_penalties([1] * length)[0], expected)
            self.assertEqual(line_penalties([0] * length)[0], expected)
        self.assertEqual(score_matrix(np.zeros((3, 3), dtype=int)).n2, 12)
        checkerboard = np.indices((6, 6)).sum(axis=0) % 2
        self.assertEqual(score_matrix(checkerboard).n1, 0)
        self.assertEqual(score_matrix(checkerboard).n2, 0)

    def test_n3_ratios_both_sides_scaling_and_virtual_border(self):
        self.assertEqual(line_penalties([1, 0, 1, 1, 1, 0, 1])[1], 80)
        pattern = [1, 1, 0, 0, 0, 0, 1, 0, 1, 1, 1, 0, 1, 0, 1, 1]
        self.assertEqual(line_penalties(pattern)[1], 40)
        self.assertEqual(line_penalties(np.repeat(pattern, 2))[1], 40)
        self.assertEqual(line_penalties([1, 0, 1, 1, 0, 1])[1], 0)
        matrix = np.array([pattern])
        self.assertEqual(score_matrix(matrix).n3, score_matrix(matrix.T).n3)

    def test_n4_integer_boundary_bands_and_tie_break(self):
        for dark, penalty in ((45, 0), (50, 0), (55, 0), (56, 10), (60, 10), (61, 20), (0, 90), (100, 90)):
            matrix = np.array([1] * dark + [0] * (100 - dark)).reshape(10, 10)
            self.assertEqual(score_matrix(matrix).n4, penalty)
        scores = [MaskScore(i, 1, 2, 3, 4) for i in reversed(range(8))]
        self.assertEqual(best_mask(scores), 0)

    def test_all_candidate_matrices_totals_and_auto_match_independent_fixture(self):
        fixture = json.loads(Path(__file__).with_name("mask_reference.json").read_text())
        for case in fixture["cases"]:
            auto = generate_qr(case["text"])
            self.assertEqual(auto.mask, case["auto_mask"])
            for expected in case["candidates"]:
                result = generate_qr(case["text"], mask=expected["mask"])
                matrix = np.array([[int(bit) for bit in row] for row in expected["matrix"]])
                np.testing.assert_array_equal(result.matrix, matrix)
                self.assertEqual(result.mask_scores[result.mask].total, expected["total"])
                self.assertEqual(result.best_mask, auto.mask)

    def test_all_masks_have_matching_format_and_recover_original_payload(self):
        for text in ("known", " ¡ñ ", "a" * 17):
            for mask in range(8):
                result = generate_qr(text, mask=mask)
                for positions in format_positions():
                    actual = sum(int(result.matrix[r, c]) << bit for bit, (r, c) in enumerate(positions))
                    self.assertEqual(actual, format_bits("L", mask))
                _, reserved = function_patterns()
                recovered = apply_mask(result.matrix, reserved, mask)
                bits = "".join(str(int(recovered[r, c])) for r, c in data_positions(reserved))
                length = int(bits[4:12], 2)
                payload = bytes(int(bits[i:i + 8], 2) for i in range(12, 12 + 8 * length, 8))
                self.assertEqual(payload.decode("iso-8859-1"), text)

    def test_invalid_mask_and_actual_history_metadata(self):
        for invalid in (-1, 8, True, "auto"):
            with self.assertRaises(QRInputError):
                generate_qr("known", mask=invalid)
        with tempfile.TemporaryDirectory() as directory:
            history = HistoryStore(Path(directory) / "history.csv")
            result = generate("known", history=history, mask=7)
            generate("α", history=history)
            rows = history.read()
            self.assertEqual(rows["mask"].tolist(), ["7", ""])
            settings = json.loads(rows.iloc[0]["options"])
            self.assertEqual(settings["mask_requested"], 7)
            self.assertEqual(settings["best_mask"], result.qr.best_mask)
            self.assertEqual(settings["mask_scores"], [score.as_dict() for score in result.qr.mask_scores])
            self.assertIn("selected: 7", result.log.text())
            self.assertIn("All mask penalties", result.log.text())

    def test_old_csv_records_remain_readable(self):
        with tempfile.TemporaryDirectory() as directory:
            history = HistoryStore(Path(directory) / "history.csv")
            history.record("old", successful=False, timestamp="2026-11-12T10:00:00+08:00", options={}, mask=0)
            generate("known", history=history)
            self.assertEqual(len(HistoryStore(history.path).read()), 2)
