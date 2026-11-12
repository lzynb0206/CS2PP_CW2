"""End-to-end manual/automatic selection, score table, invalidation and CLI options."""

import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import tempfile
import unittest

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from qr_app.app import main
from qr_app.gui.application import apply_theme
from qr_app.gui.window import MainWindow
from qr_app.services.history import HistoryStore


class MaskDesktopTests(unittest.TestCase):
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

    def tearDown(self):
        self.window.close()
        self.window.deleteLater()
        self.app.processEvents()

    def click(self, widget):
        QTest.mouseClick(widget, Qt.LeftButton)
        self.app.processEvents()

    def test_default_auto_scores_and_manual_selection(self):
        self.assertIsNone(self.window.mask_selector.currentData())
        self.window.text_input.setPlainText("known")
        self.click(self.window.generate_button)
        qr = self.window.controller.outcome.qr
        self.assertEqual(qr.mask, qr.best_mask)
        for score in qr.mask_scores:
            self.assertEqual(self.window.mask_scores.table.item(score.mask, 5).text(), str(score.total))
        self.assertIn(f"MASK {qr.mask}", self.window.specification.text())
        self.window.tabs.setCurrentIndex(2)
        self.click(self.window.mask_scores.expand_button)
        expanded = self.window.mask_scores.expanded_dialog
        self.assertTrue(expanded.isVisible())
        manual = (qr.best_mask + 1) % 8
        self.window.mask_selector.setCurrentIndex(self.window.mask_selector.findData(manual))
        self.assertFalse(self.window.preview.has_image)
        self.assertFalse(expanded.isVisible())
        self.assertFalse(self.window.save_image_button.isEnabled())
        self.assertEqual(self.window.mask_scores.table.rowCount(), 0)
        self.click(self.window.generate_button)
        self.assertEqual(self.window.controller.outcome.qr.mask, manual)
        self.assertIn("手动", self.window.mask_scores.summary.text())
        self.assertIn("采用", self.window.mask_scores.table.item(manual, 6).text())
        self.assertEqual(self.history.read().iloc[-1]["mask"], str(manual))

    def test_error_and_clear_remove_old_scores(self):
        self.window.text_input.setPlainText("known")
        self.click(self.window.generate_button)
        self.window.text_input.setPlainText("α")
        self.click(self.window.generate_button)
        self.assertEqual(self.window.mask_scores.table.rowCount(), 0)
        self.assertIn("待生成", self.window.specification.text())
        self.assertEqual(self.history.read().iloc[-1]["mask"], "")
        self.click(self.window.clear_button)
        self.assertEqual(self.window.mask_scores.table.rowCount(), 0)

    def test_cli_manual_mask_and_default_auto_history(self):
        directory = Path(self.directory.name)
        with redirect_stdout(StringIO()):
            for flag in ([], ["--mask", "6"]):
                self.assertEqual(main(["--text", "known", "--output", str(directory / "qr.png"),
                                       "--history-file", str(self.history.path), *flag]), 0)
        rows = self.history.read()
        self.assertEqual(rows.iloc[1]["mask"], "6")
        self.assertEqual(json.loads(rows.iloc[0]["options"])["mask_requested"], "auto")
        self.assertEqual(len(json.loads(rows.iloc[0]["options"])["mask_scores"]), 8)
