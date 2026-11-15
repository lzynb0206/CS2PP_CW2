"""Exercise actual image I/O, desktop imports/exports, stale results and CLI."""

import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
from PySide6.QtCore import Qt
from PySide6.QtGui import QImage
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from qr_app.app import main
from qr_app.core.appearance import PRESETS
from qr_app.gui.application import apply_theme
from qr_app.gui.window import MainWindow
from qr_app.services.decoding import decode_file
from qr_app.services.generation import generate
from qr_app.services.history import HistoryStore
from test_decoder import EXTRA, MASKS, changed_codewords, grid, raster


def image_file(path, pixels, quality=-1):
    pixels = np.ascontiguousarray(pixels, dtype=np.uint8)
    image = QImage(pixels.data, pixels.shape[1], pixels.shape[0], pixels.strides[0], QImage.Format_Grayscale8).copy()
    assert image.save(str(path), quality=quality)
    return path


class DecodeFileTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.folder = Path(self.directory.name)
        self.matrix = grid(MASKS[0]["candidates"][6])

    def test_png_jpeg_bmp_and_transparency_read_pixels(self):
        for suffix in ("png", "jpg", "bmp"):
            path = image_file(self.folder / f"code.{suffix}", raster(self.matrix, 8), 88)
            outcome = decode_file(path)
            self.assertTrue(outcome.successful, outcome.error)
            self.assertEqual(outcome.result.text, "known")
            self.assertEqual(outcome.result.mask, 6)
        pixels = raster(self.matrix, 8)
        rgba = np.zeros((*pixels.shape, 4), dtype=np.uint8)
        rgba[:, :, 3] = 255 - pixels  # black modules; white areas fully transparent
        image = QImage(rgba.data, rgba.shape[1], rgba.shape[0], rgba.strides[0], QImage.Format_RGBA8888).copy()
        path = self.folder / "transparent.png"
        self.assertTrue(image.save(str(path)))
        self.assertEqual(decode_file(path).result.text, "known")

    def test_all_existing_presets_frames_and_large_output(self):
        from dataclasses import replace
        for preset in PRESETS.values():
            for frame in (False, True):
                style = replace(preset.appearance, frame=frame)
                path = self.folder / "styled.png"
                path.write_bytes(generate("known", appearance=style).png)
                outcome = decode_file(path)
                self.assertTrue(outcome.successful, outcome.error)
                self.assertEqual(outcome.result.text, "known")
        style = replace(PRESETS["standard"].appearance, scale=64, quiet_zone=12, frame=True)
        path.write_bytes(generate("known", appearance=style).png)
        self.assertTrue(decode_file(path).successful)

    def test_missing_corrupt_wrong_format_blank_and_size_limits(self):
        invalid = self.folder / "invalid.png"
        invalid.write_text("This is not a picture.")
        truncated = self.folder / "truncated.png"
        path = image_file(self.folder / "real.png", raster(self.matrix))
        truncated.write_bytes(path.read_bytes()[:50])
        blank = image_file(self.folder / "blank.png", np.full((100, 100), 255))
        large = image_file(self.folder / "large.png", np.zeros((21, 4097)))
        huge_file = self.folder / "huge.png"
        with huge_file.open("wb") as stream:
            stream.truncate(32 * 1024 * 1024 + 1)
        for path in (invalid, truncated, blank, large, huge_file, self.folder / "missing.png", self.folder):
            with self.subTest(path=path.name):
                result = decode_file(path)
                self.assertFalse(result.successful)
                self.assertIsNone(result.result)
                self.assertIn("ERROR", result.log.text())

    def test_cli_exact_output_log_failure_and_no_history(self):
        text = EXTRA["controls"]["text"]
        image = image_file(self.folder / "input.png", raster(grid(EXTRA["controls"])))
        output, log, history = (self.folder / name for name in ("decoded.txt", "decode.txt", "history.csv"))
        stdout = StringIO()
        with redirect_stdout(stdout):
            code = main(["--decode", str(image), "--decoded-output", str(output), "--log", str(log), "--history-file", str(history)])
        self.assertEqual(code, 0)
        self.assertEqual(stdout.getvalue(), text)
        self.assertEqual(output.read_bytes(), text.encode("utf-8"))
        self.assertIn("SUCCESS", log.read_text())
        self.assertFalse(history.exists())
        with redirect_stderr(StringIO()):
            self.assertEqual(main(["--decode", str(self.folder / "missing.png"), "--log", str(log)]), 2)
        self.assertIn("ERROR", log.read_text())


class DecodeDesktopTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        apply_theme(cls.app)

    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.folder = Path(self.directory.name)
        self.history = HistoryStore(self.folder / "history.csv")
        self.window = MainWindow(self.history)
        self.window.show()
        self.click(self.window.decode_button)
        self.dialog = self.window.controller.decode_dialog

    def tearDown(self):
        self.dialog.close()
        self.window.close()
        self.window.deleteLater()
        self.app.processEvents()

    def click(self, widget):
        QTest.mouseClick(widget, Qt.LeftButton)
        self.app.processEvents()

    def import_file(self, path):
        with patch("qr_app.gui.decoding.choose_image_path", return_value=path):
            self.click(self.dialog.import_button)

    def test_import_copy_save_preserves_control_bytes_and_generation(self):
        self.window.text_input.setPlainText("keep")
        self.click(self.window.generate_button)
        generation = self.window.controller.outcome
        expected = EXTRA["controls"]["text"]
        path = image_file(self.folder / "code.png", raster(grid(EXTRA["controls"])))
        self.import_file(path)
        self.assertTrue(self.dialog.outcome.successful)
        self.assertIn("Version 1 / ECC L / 掩码 5", self.dialog.summary.text())
        self.assertEqual(self.dialog.outcome.result.text, expected)
        self.click(self.dialog.copy_button)
        self.assertEqual(self.app.clipboard().text(), expected)
        output = self.folder / "text.txt"
        with patch("qr_app.gui.decoding.choose_text_path", return_value=output):
            self.click(self.dialog.save_button)
        self.assertEqual(output.read_bytes(), expected.encode("utf-8"))
        log = self.folder / "trace.txt"
        with patch("qr_app.gui.decoding.choose_text_path", return_value=log):
            self.click(self.dialog.log_button)
        self.assertIn("26 codewords", log.read_text())
        self.assertIs(self.window.controller.outcome, generation)
        self.assertEqual(len(self.history.read()), 1)
        self.assertEqual(self.history.read().iloc[0]["text"], "keep")

    def test_cancel_keeps_result_failed_import_clears_it_and_recovers(self):
        path = image_file(self.folder / "code.png", raster(grid(MASKS[0]["candidates"][2])))
        self.import_file(path)
        success = self.dialog.outcome
        self.import_file(None)
        self.assertIs(self.dialog.outcome, success)
        self.import_file(self.folder / "missing.png")
        self.assertFalse(self.dialog.outcome.successful)
        self.assertEqual(self.dialog.text.toPlainText(), "")
        self.assertEqual(self.dialog.matrix.toPlainText(), "")
        self.assertFalse(self.dialog.copy_button.isEnabled())
        self.assertFalse(self.dialog.save_button.isEnabled())
        self.assertTrue(self.dialog.log_button.isEnabled())
        self.assertIn("ERROR", self.dialog.trace.toPlainText())
        self.import_file(path)
        self.assertTrue(self.dialog.outcome.successful)
        self.assertTrue(self.dialog.copy_button.isEnabled())
        self.assertFalse(self.history.path.exists())

    def test_save_cancel_failure_and_successful_error_correction(self):
        matrix = changed_codewords(grid(MASKS[0]["candidates"][1]), {1: 15, 12: 17, 25: 18})
        path = image_file(self.folder / "damaged.png", raster(matrix))
        self.import_file(path)
        self.assertIn("已纠正 3 个码字", self.dialog.summary.text())
        with patch("qr_app.gui.decoding.choose_text_path", return_value=None):
            self.click(self.dialog.save_button)
        with patch("qr_app.gui.decoding.choose_text_path", return_value=self.folder / "result.txt"), \
                patch("qr_app.gui.decoding.write_bytes", side_effect=PermissionError("read only")):
            self.click(self.dialog.save_button)
        self.assertIn("保存失败", self.dialog.summary.text())
        self.assertTrue(self.dialog.outcome.successful)
        self.assertTrue(self.dialog.copy_button.isEnabled())

    def test_file_menu_open_and_window_reuse(self):
        path = image_file(self.folder / "code.png", raster(grid(MASKS[0]["candidates"][0])))
        with patch("qr_app.gui.decoding.choose_image_path", return_value=path):
            self.dialog.import_image()
        self.dialog.close()
        self.window.decode_action.trigger()
        self.app.processEvents()
        self.assertIs(self.window.controller.decode_dialog, self.dialog)
        self.assertTrue(self.dialog.isVisible())
        self.assertEqual(self.dialog.outcome.result.text, "known")
        self.assertTrue(self.dialog.text.isReadOnly())
        self.assertTrue(self.dialog.trace.isReadOnly())
