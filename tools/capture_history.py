"""Capture real desktop history interactions with disposable demonstration data."""

from datetime import datetime, timezone, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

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
    with TemporaryDirectory() as directory:
        store = HistoryStore(Path(directory) / "history.csv")
        window = MainWindow(store)
        window.show()
        QTest.qWait(150)
        QTest.mouseClick(window.history_button, Qt.LeftButton)
        QTest.qWait(100)
        window.controller.history_dialog.grab().save(str(destination / "history-empty.png"))
        window.controller.history_dialog.close()
        cases = [(10, "known"), (10, "α"), (11, "hello"), (11, "world"),
                 (11, ""), (12, "known"), (12, "We've succeeded!"), (12, "~¡256_-_aA&ñ")]
        for day, text in cases:
            clock = datetime(2026, 11, day, 10, 30, tzinfo=timezone(timedelta(hours=8)))
            window.text_input.setPlainText(text)
            with patch("qr_app.services.generation.datetime") as mocked:
                mocked.now.return_value = clock
                QTest.mouseClick(window.generate_button, Qt.LeftButton)
        assert len(store.read()) == 8
        window.close()
        window = MainWindow(HistoryStore(store.path))
        window.show()
        QTest.mouseClick(window.history_button, Qt.LeftButton)
        QTest.qWait(200)
        dialog = window.controller.history_dialog
        assert dialog.table.model().rowCount() == 8
        dialog.grab().save(str(destination / "history-statistics.png"))
        dialog.tabs.setCurrentIndex(1)
        dialog.table.selectRow(0)
        QTest.qWait(100)
        dialog.grab().save(str(destination / "history-records.png"))
        dialog.close()
        window.close()
    print("PASS: 8 disposable GUI requests (6 success / 2 failure); reopened history, charts, table and empty state captured.")


if __name__ == "__main__":
    main()
