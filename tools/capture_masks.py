"""Real Qt manual/automatic interactions plus scan samples for all eight masks."""

from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from qr_app.core.appearance import Appearance, PRESETS
from qr_app.gui.application import apply_theme
from qr_app.gui.window import MainWindow
from qr_app.services.generation import generate
from qr_app.services.history import HistoryStore


def main():
    evidence = Path("evidence")
    scans = evidence / "mask-scan"
    scans.mkdir(parents=True, exist_ok=True)
    for mask in range(8):
        for name, style in (("plain", Appearance()), ("styled", replace(PRESETS["warm"].appearance, frame=True))):
            result = generate("known", mask=mask, appearance=style)
            assert result.successful and result.qr.mask == mask
            (scans / f"mask-{mask}-{name}.png").write_bytes(result.png)
    (scans / "automatic.png").write_bytes(generate("known").png)
    app = QApplication([])
    apply_theme(app)
    with TemporaryDirectory() as directory:
        history = HistoryStore(Path(directory) / "history.csv")
        window = MainWindow(history)
        window.show()
        QTest.qWait(150)
        window.text_input.setPlainText("known")
        QTest.mouseClick(window.generate_button, Qt.LeftButton)
        window.tabs.setCurrentIndex(2)
        QTest.qWait(100)
        assert window.controller.outcome.qr.mask == 7
        window.grab().save(str(evidence / "mask-automatic.png"))
        window.preview.grab().save(str(scans / "desktop-automatic.png"))
        QTest.mouseClick(window.mask_scores.expand_button, Qt.LeftButton)
        QTest.qWait(100)
        window.mask_scores.expanded_dialog.grab().save(str(evidence / "mask-scores.png"))
        window.mask_scores.expanded_dialog.close()
        window.mask_selector.setCurrentIndex(window.mask_selector.findData(0))
        assert not window.preview.has_image
        QTest.mouseClick(window.generate_button, Qt.LeftButton)
        QTest.qWait(100)
        assert window.controller.outcome.qr.mask == 0
        window.grab().save(str(evidence / "mask-manual.png"))
        window.preview.grab().save(str(scans / "desktop-manual.png"))
        assert history.read()["mask"].tolist() == ["7", "0"]
        window.close()
    print("PASS: auto/manual GUI, expanded scores and history checked; 19 scan images prepared.")


if __name__ == "__main__":
    main()
