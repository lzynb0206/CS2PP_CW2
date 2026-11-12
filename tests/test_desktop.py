"""Exercise real Qt widgets and shared services without requiring a display server."""

import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from qr_app.core.encoder import DEMO_TEXTS
from qr_app.gui.application import apply_theme
from qr_app.gui.window import MainWindow
from qr_app.services.history import HistoryStore


class DesktopTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        apply_theme(cls.app)

    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.history = HistoryStore(Path(self.directory.name) / "history.csv")
        self.window = MainWindow(self.history)
        self.window.show()
        self.app.processEvents()

    def tearDown(self):
        self.window.close()
        self.window.deleteLater()
        self.app.processEvents()

    def click(self, widget):
        QTest.mouseClick(widget, Qt.LeftButton)
        self.app.processEvents()

    def generate(self, text="known"):
        self.window.text_input.setPlainText(text)
        self.click(self.window.generate_button)

    def test_generate_has_image_matrix_and_log(self):
        self.generate()
        self.assertTrue(self.window.preview.has_image)
        self.assertTrue(self.window.save_image_button.isEnabled())
        self.assertTrue(self.window.save_action.isEnabled())
        self.assertIn("SUCCESS", self.window.trace.toPlainText())
        self.assertEqual(len(self.window.matrix_view.toPlainText().splitlines()), 21)
        self.assertEqual(self.window.capacity.text(), "5 / 17 字节")

    def test_changed_input_invalidates_old_result(self):
        self.generate()
        self.window.text_input.setPlainText("different")
        self.assertFalse(self.window.preview.has_image)
        self.assertFalse(self.window.save_image_button.isEnabled())
        self.assertFalse(self.window.save_log_button.isEnabled())
        self.assertIsNone(self.window.controller.outcome)
        self.assertEqual(self.window.trace.toPlainText(), "")

    def test_latin1_and_whitespace_are_preserved(self):
        text = " ¡\u00a0ñ\n "
        self.generate(text)
        self.assertEqual(self.window.input_text(), text)
        self.assertTrue(self.window.controller.outcome.successful)
        self.assertIn(repr(text), self.window.controller.outcome.log.text())

    def test_invalid_input_retains_log_and_recovers(self):
        for text in ("", DEMO_TEXTS[3], DEMO_TEXTS[4]):
            with self.subTest(text=text):
                self.generate(text)
                self.assertFalse(self.window.preview.has_image)
                self.assertFalse(self.window.save_image_button.isEnabled())
                self.assertTrue(self.window.save_log_button.isEnabled())
                self.assertIn("ERROR", self.window.trace.toPlainText())
                self.assertTrue(self.window.status.property("error"))
        self.generate()
        self.assertTrue(self.window.preview.has_image)
        self.assertFalse(self.window.status.property("error"))

    def test_native_save_actions_export_correct_files(self):
        self.generate()
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            with patch("qr_app.gui.controller.choose_export_path", return_value=folder / "qr.png"):
                self.click(self.window.save_image_button)
            self.assertEqual((folder / "qr.png").read_bytes(), self.window.controller.outcome.png)
            self.generate("α")
            with patch("qr_app.gui.controller.choose_export_path", return_value=folder / "trace.txt"):
                self.click(self.window.save_log_button)
            self.assertIn("ERROR", (folder / "trace.txt").read_text())

    def test_save_cancel_and_write_failure(self):
        self.generate()
        with patch("qr_app.gui.controller.choose_export_path", return_value=None), \
                patch("qr_app.gui.controller.export_image") as export:
            self.click(self.window.save_image_button)
            export.assert_not_called()
        with patch("qr_app.gui.controller.choose_export_path", return_value=Path("unused.png")), \
                patch("qr_app.gui.controller.export_image", side_effect=OSError("disk full")), \
                patch("qr_app.gui.controller.QMessageBox.warning") as warning:
            self.click(self.window.save_image_button)
            warning.assert_called_once()
            self.assertIn("保存失败", self.window.status.text())
        self.assertTrue(self.window.preview.has_image)

    def test_samples_clear_and_information(self):
        for index, sample in enumerate(DEMO_TEXTS):
            self.window.samples.setCurrentIndex(index)
            self.click(self.window.load_sample_button)
            self.assertEqual(self.window.text_input.toPlainText(), sample)
        self.generate()
        self.click(self.window.clear_button)
        self.assertFalse(self.window.preview.has_image)
        self.assertEqual(self.window.text_input.toPlainText(), "")
        self.assertEqual(self.window.capacity.text(), "0 / 17 字节")
        self.click(self.window.information_button)
        dialog = self.window.controller.information_dialog
        self.assertTrue(dialog.isVisible())
        self.assertIn("隐私与安全", dialog.text.toPlainText())
        dialog.close()

    def test_history_reopens_after_window_restart_and_charts_match(self):
        self.generate("known")
        self.generate("α")
        self.click(self.window.clear_button)
        self.assertEqual(len(self.history.read()), 2)
        self.window.close()
        self.window.deleteLater()
        self.app.processEvents()
        self.window = MainWindow(HistoryStore(self.history.path))
        self.window.show()
        self.click(self.window.history_button)
        dialog = self.window.controller.history_dialog
        self.assertTrue(dialog.isVisible())
        self.assertEqual(dialog.table.model().rowCount(), 2)
        self.assertIn("成功  1", dialog.summary_label.text())
        self.assertIn("失败  1", dialog.summary_label.text())
        bars, trend = dialog.figure.axes
        self.assertEqual([bar.get_height() for bar in bars.patches], [2, 0, 0, 0])
        self.assertEqual(list(trend.lines[0].get_ydata()), [1])
        self.assertEqual(list(trend.lines[1].get_ydata()), [1])
        self.generate("next")
        self.assertEqual(dialog.table.model().rowCount(), 3)
        dialog.tabs.setCurrentIndex(1)
        dialog.table.selectRow(0)
        self.assertIn("输入原文：next", dialog.details.toPlainText())

    def test_history_empty_state_and_external_refresh(self):
        self.click(self.window.history_button)
        dialog = self.window.controller.history_dialog
        self.assertEqual(dialog.table.model().rowCount(), 0)
        self.assertIn("暂无记录", dialog.message.text())
        from qr_app.services.generation import generate
        generate("external", history=HistoryStore(self.history.path), source="cli")
        self.click(dialog.refresh_button)
        self.assertEqual(dialog.table.model().rowCount(), 1)

    def test_history_storage_failure_keeps_preview_and_shows_warning(self):
        with patch("qr_app.services.history.write_bytes", side_effect=OSError("disk full")):
            self.generate("known")
        self.assertTrue(self.window.preview.has_image)
        self.assertTrue(self.window.save_image_button.isEnabled())
        self.assertIn("历史未保存", self.window.status.text())
        self.assertTrue(self.window.status.property("error"))

    def test_corrupt_history_dialog_can_recover(self):
        self.history.path.write_text("broken file")
        self.click(self.window.history_button)
        dialog = self.window.controller.history_dialog
        self.assertIn("历史暂不可用", dialog.summary_label.text())
        self.assertIsNone(dialog.table.model())
        self.history.path.unlink()
        self.click(dialog.refresh_button)
        self.assertEqual(dialog.table.model().rowCount(), 0)
