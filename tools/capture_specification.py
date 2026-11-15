"""Native UI evidence for all eight real specifications, using disposable history."""

from pathlib import Path
from tempfile import TemporaryDirectory

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from qr_app.core.specification import SPECS
from qr_app.gui.application import apply_theme
from qr_app.gui.window import MainWindow
from qr_app.services.generation import generate
from qr_app.services.history import HistoryStore, summarize


def main():
    root = Path(__file__).resolve().parents[1]
    evidence = root / "evidence"
    scans = evidence / "specification-scan"
    scans.mkdir(exist_ok=True)
    app = QApplication([])
    apply_theme(app)
    with TemporaryDirectory() as directory:
        history = HistoryStore(Path(directory) / "history.csv")
        for version, level in SPECS:
            result = generate("known", version=version, ecc_level=level, history=history, source="demo")
            assert result.successful
            (scans / f"v{version}-{level}.png").write_bytes(result.png)
        window = MainWindow(history)
        window.show()
        QTest.qWait(200)
        window.text_input.setPlainText("Sugarplum_Fairy_Nightmare")
        QTest.mouseClick(window.generate_button, Qt.LeftButton)
        assert window.controller.outcome.qr.version == 2
        QTest.qWait(100)
        window.grab().save(str(evidence / "specification-auto-v2.png"))
        window.version_selector.setCurrentIndex(window.version_selector.findData(2))
        window.ecc_selector.setCurrentIndex(window.ecc_selector.findData("H"))
        window.text_input.setPlainText("known")
        QTest.mouseClick(window.generate_button, Qt.LeftButton)
        assert window.controller.outcome.qr.ecc_level == "H"
        QTest.qWait(100)
        window.grab().save(str(evidence / "specification-manual-v2h.png"))
        (evidence / "specification-v2h-log.txt").write_text(window.controller.outcome.log.text())
        QTest.mouseClick(window.appearance_button, Qt.LeftButton)
        QTest.qWait(100)
        appearance = window.controller.appearance_dialog
        assert "528 × 528" in appearance.metrics.text()
        appearance.grab().save(str(evidence / "specification-appearance.png"))
        appearance.reject()
        QTest.mouseClick(window.decode_button, Qt.LeftButton)
        decoder = window.controller.decode_dialog
        decoder.load_path(scans / "v2-H.png")
        assert (decoder.outcome.result.version, decoder.outcome.result.ecc_level) == (2, "H")
        QTest.qWait(100)
        decoder.grab().save(str(evidence / "specification-decode-v2h.png"))
        decoder.close()
        window.resize(1020, 820)
        QTest.qWait(100)
        window.grab().save(str(evidence / "specification-compact.png"))
        window.resize(1220, 900)
        window.version_selector.setCurrentIndex(window.version_selector.findData(1))
        window.text_input.setPlainText("12345678")
        QTest.mouseClick(window.generate_button, Qt.LeftButton)
        assert not window.controller.outcome.successful and "超出容量" in window.capacity.text()
        QTest.qWait(100)
        window.grab().save(str(evidence / "specification-capacity-error.png"))
        window.version_selector.setCurrentIndex(0)
        window.ecc_selector.setCurrentIndex(0)
        window.text_input.setPlainText("α")
        QTest.mouseClick(window.generate_button, Qt.LeftButton)
        QTest.mouseClick(window.history_button, Qt.LeftButton)
        QTest.qWait(200)
        summary = summarize(history.read())
        assert (summary.total, summary.succeeded, summary.failed) == (12, 10, 2)
        assert summary.ecc_counts.tolist() == [3, 2, 2, 4, 1]
        window.controller.history_dialog.grab().save(str(evidence / "specification-history.png"))
        window.controller.history_dialog.close()
        window.close()
    print("PASS: 8 scan samples; native automatic V2, manual V2-H, appearance, decode, capacity error and 12-request history checked.")


if __name__ == "__main__":
    main()
