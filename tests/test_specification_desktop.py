"""Version/ECC controls, CLI, history and V2 appearance integration."""

import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from qr_app.app import main
from qr_app.core.specification import SPECS
from qr_app.gui.application import apply_theme
from qr_app.gui.window import MainWindow
from qr_app.services.decoding import decode_file
from qr_app.services.generation import generate
from qr_app.services.history import HistoryError, HistoryStore, summarize


class SpecificationServiceTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.folder = Path(self.directory.name)
        self.store = HistoryStore(self.folder / "history.csv")

    def test_history_records_final_specs_manual_failure_and_unresolved_auto(self):
        for version, level in SPECS:
            result = generate("known", history=self.store, version=version, ecc_level=level)
            self.assertTrue(result.successful)
        generate("a" * 33, history=self.store)
        generate("a" * 15, history=self.store, version=2, ecc_level="H")
        frame = self.store.read()
        self.assertEqual(list(zip(frame.version[:8], frame.ecc_level[:8])), [(str(v), level) for v, level in SPECS])
        self.assertEqual((frame.iloc[8]["version"], frame.iloc[8]["ecc_level"], frame.iloc[8]["mask"]), ("", "", ""))
        self.assertEqual((frame.iloc[9]["version"], frame.iloc[9]["ecc_level"], frame.iloc[9]["mask"]), ("2", "H", ""))
        for index, (version, level) in enumerate(SPECS):
            options = json.loads(frame.iloc[index]["options"])
            self.assertEqual(options["version_requested"], version)
            self.assertEqual(options["ecc_requested"], level)
            self.assertEqual(options["capacity_bytes"], SPECS[version, level].capacity)
        summary = summarize(frame)
        self.assertEqual(summary.ecc_counts.tolist(), [2, 2, 2, 3, 1])
        self.assertEqual((summary.total, summary.succeeded, summary.failed), (10, 8, 2))
        invalid = frame.copy()
        invalid.loc[0, "version"] = ""
        with self.assertRaises(ValueError):
            HistoryStore._validate(invalid)
        invalid = frame.copy()
        invalid.loc[0, "ecc_level"] = ""
        with self.assertRaises(ValueError):
            HistoryStore._validate(invalid)

    def test_failed_render_keeps_actual_auto_resolution(self):
        with patch("qr_app.services.generation.png_bytes", side_effect=RuntimeError("render error")):
            result = generate("a" * 24, history=self.store)
        self.assertFalse(result.successful)
        row = self.store.read().iloc[0]
        self.assertEqual((row.version, row.ecc_level), ("2", "L"))
        self.assertIn(row["mask"], list(map(str, range(8))))
        self.assertEqual(json.loads(row.options)["capacity_bytes"], 32)

    def test_cli_auto_manual_demo_and_gui_initial_options(self):
        output = self.folder / "code.png"
        log = self.folder / "trace.txt"
        base = ["--output", str(output), "--log", str(log), "--history-file", str(self.store.path)]
        with redirect_stdout(StringIO()):
            self.assertEqual(main(["--text", "a" * 32, *base]), 0)
            self.assertEqual((decode_file(output).result.version, decode_file(output).result.ecc_level), (2, "L"))
            self.assertEqual(main(["--text", "known", "--qr-version", "2", "--ecc", "Q", "--mask", "4", *base]), 0)
            result = decode_file(output).result
            self.assertEqual((result.version, result.ecc_level, result.mask), (2, "Q", 4))
            self.assertIn("capacity 20", log.read_text())
            self.assertEqual(main(["--text", "a" * 8, "--qr-version", "1", "--ecc", "H", *base]), 2)
            self.assertIn("at most 7", log.read_text())
            self.assertEqual(main(["--demo", "--demo-dir", str(self.folder / "demos"), "--history-file", str(self.store.path)]), 0)
            self.assertEqual(decode_file(self.folder / "demos/demo_5.png").result.version, 2)
        with patch("qr_app.gui.application.run_desktop", return_value=0) as start:
            self.assertEqual(main(["--gui", "--qr-version", "2", "--ecc", "H", "--mask", "6", "--history-file", str(self.store.path)]), 0)
            self.assertEqual(start.call_args.args[1:], (6, 2, "H"))


class SpecificationDesktopTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        apply_theme(cls.app)

    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.store = HistoryStore(Path(self.directory.name) / "history.csv")
        self.window = MainWindow(self.store)
        self.window.show()

    def tearDown(self):
        for child in (self.window.controller.appearance_dialog, self.window.controller.large_preview_dialog):
            if child:
                child.close()
        self.window.close()
        self.window.deleteLater()
        self.app.processEvents()

    def click(self, widget):
        QTest.mouseClick(widget, Qt.LeftButton)
        self.app.processEvents()

    def select(self, widget, value):
        widget.setCurrentIndex(widget.findData(value))
        self.app.processEvents()

    def test_all_combinations_report_capacity_size_and_history(self):
        self.window.text_input.setPlainText("known")
        for (version, level), spec in SPECS.items():
            self.select(self.window.version_selector, version)
            self.select(self.window.ecc_selector, level)
            self.assertEqual(self.window.capacity.text(), f"5 / {spec.capacity} 字节")
            self.click(self.window.generate_button)
            self.assertTrue(self.window.controller.outcome.successful)
            self.assertIn(f"VERSION {version}   /   ECC {level}", self.window.specification.text())
            self.assertEqual(self.window.preview._modules, spec.size + 8)
            self.assertEqual(len(self.window.matrix_view.toPlainText().splitlines()), spec.size)
            self.assertIn(spec.describe(), self.window.trace.toPlainText())
        self.assertEqual(len(self.store.read()), 8)

    def test_auto_upgrade_fixed_capacity_failure_and_recovery(self):
        self.assertIsNone(self.window.version_selector.currentData())
        self.assertIsNone(self.window.ecc_selector.currentData())
        self.window.text_input.setPlainText("a" * 25)
        self.assertEqual(self.window.capacity.text(), "25 / 32 字节")
        self.assertIn("自动使用 V2", self.window.spec_notice.text())
        self.click(self.window.generate_button)
        self.assertEqual(self.window.controller.outcome.qr.version, 2)
        self.select(self.window.version_selector, 1)
        self.assertFalse(self.window.preview.has_image)
        self.assertFalse(self.window.save_image_button.isEnabled())
        self.assertEqual(self.window.mask_scores.table.rowCount(), 0)
        self.assertIn("超出容量", self.window.capacity.text())
        self.click(self.window.generate_button)
        self.assertFalse(self.window.controller.outcome.successful)
        self.assertTrue(self.window.save_log_button.isEnabled())
        self.select(self.window.version_selector, 2)
        self.select(self.window.ecc_selector, "M")
        self.click(self.window.generate_button)
        self.assertEqual(self.window.controller.outcome.qr.ecc_level, "M")
        self.assertEqual(self.window.capacity.text(), "25 / 26 字节")

    def test_settings_invalidate_old_large_preview_but_keep_manual_mask(self):
        self.window.text_input.setPlainText("known")
        self.select(self.window.mask_selector, 7)
        self.click(self.window.generate_button)
        self.click(self.window.large_preview_button)
        large = self.window.controller.large_preview_dialog
        self.assertTrue(large.isVisible())
        self.select(self.window.ecc_selector, "H")
        self.assertFalse(large.isVisible())
        self.assertIsNone(self.window.controller.outcome)
        self.assertFalse(self.window.save_action.isEnabled())
        self.assertEqual(self.window.mask_selector.currentData(), 7)
        self.click(self.window.generate_button)
        result = self.window.controller.outcome.qr
        self.assertEqual((result.ecc_level, result.mask), ("H", 7))

    def test_v2_appearance_preview_and_export_use_correct_geometry(self):
        self.select(self.window.version_selector, 2)
        self.select(self.window.ecc_selector, "H")
        self.window.text_input.setPlainText("known")
        self.click(self.window.generate_button)
        self.click(self.window.appearance_button)
        dialog = self.window.controller.appearance_dialog
        self.assertIn("528 × 528", dialog.metrics.text())
        self.assertEqual(dialog.preview._modules, 33)
        dialog.frame.setChecked(True)
        self.click(dialog.apply_button)
        self.assertIsNone(self.window.controller.outcome)
        self.click(self.window.generate_button)
        self.assertEqual(self.window.preview._modules, 37)
        self.click(self.window.large_preview_button)
        self.assertEqual(self.window.controller.large_preview_dialog.preview._modules, 37)
        output = Path(self.directory.name) / "v2h.png"
        with patch("qr_app.gui.controller.choose_export_path", return_value=output):
            self.click(self.window.save_image_button)
        decoded = decode_file(output)
        self.assertTrue(decoded.successful)
        self.assertEqual((decoded.result.text, decoded.result.version, decoded.result.ecc_level), ("known", 2, "H"))

    def test_manual_initial_selection_and_clear_preserve_settings(self):
        self.window.close()
        self.window.deleteLater()
        self.app.processEvents()
        self.window = MainWindow(self.store, mask=2, version=2, ecc_level="Q")
        self.window.show()
        self.assertEqual(self.window.capacity.text(), "0 / 20 字节")
        self.window.text_input.setPlainText("known")
        self.click(self.window.generate_button)
        self.click(self.window.clear_button)
        self.assertEqual(self.window.capacity.text(), "0 / 20 字节")
        self.assertEqual(self.window.version_selector.currentData(), 2)
        self.assertEqual(self.window.ecc_selector.currentData(), "Q")
        self.assertEqual(self.window.mask_selector.currentData(), 2)
        self.assertEqual(len(self.store.read()), 1)
