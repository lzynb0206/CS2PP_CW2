"""Capture Qt controls and export reproducible QR readability samples."""

from dataclasses import replace
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from matplotlib.image import imread, imsave
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from qr_app.core.appearance import PRESETS
from qr_app.gui.application import apply_theme
from qr_app.gui.window import MainWindow
from qr_app.services.generation import generate
from qr_app.services.history import HistoryStore


def main():
    evidence = Path("evidence")
    scans = evidence / "appearance-scan"
    scans.mkdir(parents=True, exist_ok=True)
    # Synthetic software degradations are not substitutes for real hardware testing.
    for key, preset in PRESETS.items():
        for frame in (False, True):
            style = replace(preset.appearance, frame=frame)
            outcome = generate("known", appearance=style)
            assert outcome.successful
            name = key + ("-frame" if frame else "")
            (scans / f"{name}.png").write_bytes(outcome.png)
            rgba = imread(BytesIO(outcome.png), format="png")
            grey = rgba[:, :, :3] @ np.array([0.2126, 0.7152, 0.0722])
            dim = np.repeat((grey * 0.55)[:, :, None], 3, axis=2)
            imsave(scans / f"{name}-dim-grey-half.png", dim[::2, ::2], format="png")
    app = QApplication([])
    apply_theme(app)
    with TemporaryDirectory() as directory:
        window = MainWindow(HistoryStore(Path(directory) / "history.csv"))
        window.show()
        QTest.qWait(150)
        window.text_input.setPlainText("known")
        QTest.mouseClick(window.generate_button, Qt.LeftButton)
        QTest.mouseClick(window.appearance_button, Qt.LeftButton)
        dialog = window.controller.appearance_dialog
        dialog.presets.setCurrentIndex(dialog.presets.findData("warm"))
        dialog.frame.setChecked(True)
        QTest.qWait(100)
        dialog.grab().save(str(evidence / "appearance-settings.png"))
        dialog.foreground.setText("#999999")
        QTest.qWait(100)
        assert not dialog.apply_button.isEnabled()
        dialog.grab().save(str(evidence / "appearance-warning.png"))
        dialog.presets.setCurrentIndex(dialog.presets.findData("large"))
        dialog.large_text.setChecked(True)
        QTest.mouseClick(dialog.apply_button, Qt.LeftButton)
        QTest.mouseClick(window.generate_button, Qt.LeftButton)
        window.resize(1020, 820)
        QTest.qWait(100)
        window.grab().save(str(evidence / "appearance-large-text.png"))
        QTest.mouseClick(window.large_preview_button, Qt.LeftButton)
        QTest.qWait(100)
        large = window.controller.large_preview_dialog
        large.grab().save(str(evidence / "appearance-large-preview.png"))
        large.preview.grab().save(str(scans / "desktop-large-preview.png"))
        large.close()
        window.close()
    print("PASS: settings, low-contrast rejection, large text and enlarged QR captured; 16 export samples + actual preview prepared.")


if __name__ == "__main__":
    main()
