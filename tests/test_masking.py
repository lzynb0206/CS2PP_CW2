"""Use hand-counted cases to check penalties and mask selection."""

import unittest

import numpy as np

from qr_app.core.masking import best_mask, line_penalties, score_matrix


class MaskingTests(unittest.TestCase):
    def test_runs_and_overlapping_squares_are_counted(self):
        score = score_matrix(np.ones((5, 5), dtype=np.uint8))
        # Ten five-cell runs and sixteen overlapping 2x2 squares cost three each.
        self.assertEqual((score.n1, score.n2), (30, 48))

    def test_scaled_finder_penalty_depends_on_light_space(self):
        # Each unit spans two cells. Eight white cells count as four units.
        pattern = "11001111110011"
        for gap, expected in ((7, 0), (8, 40)):
            with self.subTest(gap=gap):
                line = "1" + "0" * gap + pattern + "001"
                self.assertEqual(line_penalties(line)[1], expected)

    def test_dark_ratio_threshold_and_mask_tie_break(self):
        scores = []
        for mask, dark in ((0, 56), (7, 55), (3, 55)):
            matrix = np.zeros((10, 10), dtype=np.uint8)
            matrix.flat[:dark] = 1
            scores.append(score_matrix(matrix, mask))
        self.assertEqual([score.n4 for score in scores], [10, 0, 0])
        self.assertEqual(best_mask(scores), 3)
