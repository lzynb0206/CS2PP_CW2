"""Capture actual Qt widgets for development evidence: python -m tools.capture_desktop."""

from pathlib import Path
from tempfile import TemporaryDirectory

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from qr_app.gui.application import apply_theme
from qr_app.gui.window import MainWindow
from qr_app.services.history import HistoryStore


def main():
    destination = Path("evidence")
    destination.mkdir(exist_ok=True)
    app = QApplication([])
    apply_theme(app)
    temporary = TemporaryDirectory()
    window = MainWindow(HistoryStore(Path(temporary.name) / "history.csv"))
    window.show()
    QTest.qWait(200)
    window.text_input.setPlainText("known")
    QTest.mouseClick(window.generate_button, Qt.LeftButton)
    QTest.qWait(100)
    assert window.preview.has_image
    window.grab().save(str(destination / "desktop-success.png"))
    window.preview.grab().save(str(destination / "desktop-preview.png"))
    window.tabs.setCurrentIndex(1)
    QTest.qWait(100)
    window.grab().save(str(destination / "desktop-matrix.png"))
    QTest.mouseClick(window.information_button, Qt.LeftButton)
    QTest.qWait(100)
    window.controller.information_dialog.grab().save(str(destination / "desktop-information.png"))
    window.controller.information_dialog.close()
    window.tabs.setCurrentIndex(0)
    window.text_input.setPlainText("From α to ɷ...")
    QTest.mouseClick(window.generate_button, Qt.LeftButton)
    QTest.qWait(100)
    assert not window.preview.has_image
    assert window.save_log_button.isEnabled()
    window.grab().save(str(destination / "desktop-error.png"))
    window.resize(1020, 760)
    window.text_input.setPlainText("known")
    QTest.mouseClick(window.generate_button, Qt.LeftButton)
    QTest.qWait(100)
    window.grab().save(str(destination / "desktop-compact.png"))
    window.close()
    temporary.cleanup()
    print("PASS: Qt widget generation, matrix tab, Information, partial error log and compact window captured.")


if __name__ == "__main__":
    main()
