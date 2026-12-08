"""Exercise the workbench through its widgets, with history and exports in a temporary directory."""

import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from PyQt5.QtWidgets import QApplication

from qr_app.gui.window import MainWindow
from qr_app.services.decoding import decode_file
from qr_app.services.history import HistoryStore


class WorkbenchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.directory = Path(directory.name)
        self.history = HistoryStore(self.directory / "history.csv")
        self.window = MainWindow(self.history)
        self.addCleanup(self.window.close)

    def decode_export(self):
        path = self.directory / "result.png"
        with patch("qr_app.gui.controller.choose_export_path", return_value=path):
            self.window.save_image_button.click()
        decoded = decode_file(path)
        self.assertTrue(decoded.successful, decoded.error)
        return decoded.result

    def test_load_sample_generates_the_selected_qr(self):
        for selector, value in ((self.window.version_selector, 2),
                                (self.window.ecc_selector, "Q"),
                                (self.window.mask_selector, 5)):
            selector.setCurrentIndex(selector.findData(value))
        sample = "We've succeeded!"
        index = self.window.samples.findData(sample)
        self.assertGreaterEqual(index, 0)
        self.window.samples.setCurrentIndex(index)
        self.assertFalse(self.window.preview.has_image)

        self.window.load_sample_button.click()

        self.assertEqual(self.window.input_text(), sample)
        self.assertTrue(self.window.preview.has_image)
        self.assertTrue(self.window.save_image_button.isEnabled())
        result = self.decode_export()
        self.assertEqual((result.text, result.version, result.ecc_level, result.mask),
                         (sample, 2, "Q", 5))
        self.assertEqual(self.history.read()["text"].tolist(), [sample])

    def test_editing_input_invalidates_the_previous_result(self):
        self.window.text_input.setPlainText("old")
        self.window.generate_button.click()
        self.assertTrue(self.window.preview.has_image)
        self.assertTrue(self.window.save_action.isEnabled())
        self.assertTrue(self.window.trace.toPlainText())
        self.assertTrue(self.window.matrix_view.toPlainText())
        self.assertEqual(len(self.window.process.steps), 8)

        self.window.text_input.setPlainText("new")

        self.assertFalse(self.window.preview.has_image)
        self.assertFalse(self.window.save_image_button.isEnabled())
        self.assertFalse(self.window.save_action.isEnabled())
        self.assertFalse(self.window.large_preview_button.isEnabled())
        self.assertEqual(self.window.trace.toPlainText(), "")
        self.assertEqual(self.window.matrix_view.toPlainText(), "")
        self.assertFalse(self.window.process.steps)
        self.assertEqual(self.history.read()["text"].tolist(), ["old"])

        self.window.generate_button.click()
        self.assertEqual(self.decode_export().text, "new")
        self.assertEqual(self.history.read()["text"].tolist(), ["old", "new"])

    def test_low_contrast_is_blocked_until_corrected(self):
        self.window.text_input.setPlainText("contrast")
        self.window.generate_button.click()
        self.window.appearance_button.click()
        dialog = self.window.controller.appearance_dialog
        original = self.window.controller.appearance

        dialog.foreground.setText("#eeeeee")  # Light grey on the default white background.

        self.assertIn("contrast", dialog.feedback.text().lower())
        self.assertFalse(dialog.preview.has_image)
        self.assertFalse(dialog.apply_button.isEnabled())
        dialog.apply_button.click()
        self.assertTrue(dialog.isVisible())
        self.assertEqual(self.window.controller.appearance, original)
        self.assertTrue(self.window.preview.has_image)

        dialog.foreground.setText("#202020")
        self.assertTrue(dialog.preview.has_image)
        self.assertTrue(dialog.apply_button.isEnabled())
        dialog.apply_button.click()
        self.assertEqual(self.window.controller.appearance.foreground, "#202020")
        self.assertFalse(self.window.preview.has_image)
        self.assertEqual(self.history.read()["text"].tolist(), ["contrast"])
