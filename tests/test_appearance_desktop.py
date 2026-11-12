"""Qt interactions for settings, cancel/apply, accessibility and scaled preview."""

import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from qr_app.core.appearance import Appearance, PRESETS
from qr_app.gui.application import apply_theme
from qr_app.gui.window import MainWindow
from qr_app.services.history import HistoryStore


class AppearanceDesktopTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        apply_theme(self.app)
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.store = HistoryStore(Path(self.directory.name) / "history.csv")
        self.window = MainWindow(self.store)
        self.window.show()
        self.window.text_input.setPlainText("known")
        self.click(self.window.generate_button)

    def tearDown(self):
        self.window.close()
        self.window.deleteLater()
        self.app.processEvents()
        apply_theme(self.app)

    def click(self, widget):
        QTest.mouseClick(widget, Qt.LeftButton)
        self.app.processEvents()

    def editor(self):
        self.click(self.window.appearance_button)
        return self.window.controller.appearance_dialog

    def test_apply_invalidates_old_result_and_exports_selected_style(self):
        dialog = self.editor()
        dialog.presets.setCurrentIndex(dialog.presets.findData("warm"))
        dialog.frame.setChecked(True)
        selected = dialog.selected_style()
        self.assertTrue(dialog.preview.has_image)
        self.click(dialog.apply_button)
        self.assertEqual(self.window.controller.appearance, selected)
        self.assertFalse(self.window.preview.has_image)
        self.assertFalse(self.window.save_image_button.isEnabled())
        self.assertEqual(len(self.store.read()), 1)
        self.click(self.window.generate_button)
        self.assertEqual(self.window.preview._modules, selected.modules)
        destination = Path(self.directory.name) / "styled.png"
        with patch("qr_app.gui.controller.choose_export_path", return_value=destination):
            self.click(self.window.save_image_button)
        self.assertEqual(destination.read_bytes(), self.window.controller.outcome.png)
        self.assertEqual(len(self.store.read()), 2)

    def test_cancel_preserves_result_and_color_picker_cancel(self):
        image = self.window.controller.outcome.png
        dialog = self.editor()
        with patch("qr_app.gui.appearance.QColorDialog.getColor", return_value=QColor()):
            dialog.choose_color(dialog.foreground)
        self.assertEqual(dialog.foreground.text(), "#000000")
        dialog.presets.setCurrentIndex(dialog.presets.findData("navy"))
        self.click(dialog.cancel_button)
        self.assertEqual(self.window.controller.appearance, Appearance())
        self.assertEqual(self.window.controller.outcome.png, image)
        self.assertEqual(len(self.store.read()), 1)

    def test_low_contrast_and_inversion_block_apply_and_reset_recovers(self):
        dialog = self.editor()
        dialog.foreground.setText("#999999")
        self.assertFalse(dialog.apply_button.isEnabled())
        self.assertIn("对比度过低", dialog.feedback.text())
        dialog.foreground.setText("#ffffff")
        dialog.background.setText("#000000")
        self.assertIn("反色", dialog.feedback.text())
        dialog.accept()
        self.assertTrue(dialog.isVisible())
        self.click(dialog.reset_button)
        self.assertTrue(dialog.apply_button.isEnabled())
        self.assertEqual(dialog.selected_style(), Appearance())

    def test_large_text_and_keyboard_focus(self):
        dialog = self.editor()
        normal = self.app.font().pointSize()
        dialog.large_text.setChecked(True)
        dialog.foreground.setFocus()
        QTest.keyClick(dialog.foreground, Qt.Key_Tab)
        self.assertIsNotNone(self.app.focusWidget())
        self.assertIsNot(self.app.focusWidget(), dialog.foreground)
        self.click(dialog.apply_button)
        self.assertGreater(self.app.font().pointSize(), normal)
        self.assertTrue(self.window.controller.large_text)
        self.assertTrue(self.window.preview.has_image)

    def test_enlarged_preview_closes_when_input_changes(self):
        dialog = self.editor()
        dialog.presets.setCurrentIndex(dialog.presets.findData("large"))
        self.click(dialog.apply_button)
        self.click(self.window.generate_button)
        self.click(self.window.large_preview_button)
        large = self.window.controller.large_preview_dialog
        self.assertTrue(large.isVisible())
        self.assertTrue(large.preview.has_image)
        self.assertEqual(large.preview._modules, PRESETS["large"].appearance.modules)
        self.window.text_input.setPlainText("changed")
        self.assertFalse(large.isVisible())
        self.assertFalse(self.window.large_preview_button.isEnabled())
