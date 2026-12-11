"""Snapshot integrity and manual navigation in the encoding walkthrough."""

import os
import unittest

import numpy as np
from PyQt5.QtWidgets import QApplication

from qr_app.core.encoder import generate_qr
from qr_app.core.steps import EncodingStep
from qr_app.gui.process import EncodingProcessWidget


class WalkthroughTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        cls.app = QApplication.instance() or QApplication([])

    def test_snapshots_are_independent_and_read_only(self):
        source = np.array([[0, 1], [1, 0]])
        step = EncodingStep("mask", "Mask", "Preview", "matrix", matrix=source, candidates=(source,))
        source[0, 0] = 1
        for saved in (step.matrix, step.candidates[0]):
            self.assertEqual(saved[0, 0], 0)
            with self.assertRaises(ValueError):
                saved[0, 0] = 1

    def test_walkthrough_explains_the_selected_mask_and_final_output(self):
        qr = generate_qr("known", version=1, ecc_level="L", mask=0)
        steps = qr.log.steps
        self.assertEqual([step.key for step in steps],
                         ["bytes", "bits", "ecc", "patterns", "placement", "masks", "mask", "final"])
        placed, masks, masked, final = steps[4:]
        self.assertEqual(masks.selected, 0)
        np.testing.assert_array_equal(masked.highlighted, placed.matrix != masked.matrix)
        np.testing.assert_array_equal(masks.candidates[0], final.matrix)
        np.testing.assert_array_equal(final.matrix, qr.matrix)

    def test_navigation_stops_at_both_ends_and_tracks_the_selected_step(self):
        viewer = EncodingProcessWidget()
        self.addCleanup(viewer.close)
        steps = generate_qr("known").log.steps
        viewer.set_steps(steps)
        self.assertFalse(viewer.previous_button.isEnabled())
        viewer.select_step(-1)
        self.assertIs(viewer.canvas.step, steps[0])

        viewer.selector.setCurrentIndex(6)
        viewer.next_button.click()
        self.assertFalse(viewer.next_button.isEnabled())
        viewer.select_step(8)
        self.assertIs(viewer.canvas.step, steps[7])
        viewer.previous_button.click()
        self.assertEqual(viewer.selector.currentIndex(), 6)
        self.assertIs(viewer.canvas.step, steps[6])
