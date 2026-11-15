"""Capture actual Qt decoder states with independent frozen sample matrices.

Run on the native desktop; imports use temporary data, never real user history.
"""

import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import numpy as np
from PySide6.QtCore import Qt
from PySide6.QtGui import QImage, QTextCursor
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from qr_app.core.encoder import data_positions, function_patterns
from qr_app.gui.application import apply_theme
from qr_app.gui.window import MainWindow
from qr_app.services.history import HistoryStore


def save_sample(path, rows):
    matrix = np.array([[int(value) for value in row] for row in rows], dtype=np.uint8)
    pixels = np.repeat(np.repeat((1 - np.pad(matrix, 4)) * 255, 12, axis=0), 12, axis=1)
    image = QImage(pixels.data, pixels.shape[1], pixels.shape[0], pixels.strides[0], QImage.Format_Grayscale8).copy()
    assert image.save(str(path))
    return matrix


def main():
    root = Path(__file__).resolve().parents[1]
    evidence = root / "evidence"
    samples = evidence / "decode-samples"
    samples.mkdir(exist_ok=True)
    fixture = json.loads((root / "tests/mask_reference.json").read_text())
    source = fixture["cases"][0]
    matrix = save_sample(samples / "known-mask3.png", source["candidates"][3]["matrix"])
    positions = list(data_positions(function_patterns()[1]))
    for index in (0, 8, 25):
        row, col = positions[index * 8]
        matrix[row, col] ^= 1
    save_sample(samples / "three-errors.png", matrix)
    extra = json.loads((root / "tests/decode_reference.json").read_text())["cases"]
    save_sample(samples / "unsupported-v3.png", next(case["matrix"] for case in extra if case["name"] == "version_3"))
    app = QApplication([])
    apply_theme(app)
    with TemporaryDirectory() as directory:
        history = HistoryStore(Path(directory) / "history.csv")
        window = MainWindow(history)
        window.show()
        QTest.qWait(200)
        QTest.mouseClick(window.decode_button, Qt.LeftButton)
        dialog = window.controller.decode_dialog
        QTest.qWait(150)
        for image, screenshot in (("known-mask3.png", "decode-success.png"),
                                  ("three-errors.png", "decode-corrected.png"),
                                  ("unsupported-v3.png", "decode-unsupported.png")):
            with patch("qr_app.gui.decoding.choose_image_path", return_value=samples / image):
                QTest.mouseClick(dialog.import_button, Qt.LeftButton)
            QTest.qWait(150)
            dialog.grab().save(str(evidence / screenshot))
            if image != "unsupported-v3.png":
                assert dialog.outcome.successful and dialog.outcome.result.text == "known"
                (evidence / image.replace(".png", "-decode.txt")).write_text(dialog.outcome.log.text())
                if image == "known-mask3.png":
                    dialog.tabs.setCurrentIndex(1)
                    dialog.trace.moveCursor(QTextCursor.Start)
                    dialog.grab().save(str(evidence / "decode-trace.png"))
            else:
                assert not dialog.outcome.successful and "Version 3" in dialog.outcome.error
                assert not dialog.copy_button.isEnabled()
        dialog.load_path(samples / "known-mask3.png")
        dialog.resize(780, 600)
        QTest.qWait(100)
        dialog.grab().save(str(evidence / "decode-compact.png"))
        dialog.close()
        window.close()
        assert not history.path.exists()
    print("PASS: native Qt import, recovered text, three-codeword repair, V3 rejection, compact layout; no history writes.")


if __name__ == "__main__":
    main()
