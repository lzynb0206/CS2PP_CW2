"""Capture native bilingual UI using disposable input, images and history."""

from pathlib import Path
from tempfile import TemporaryDirectory

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from qr_app.gui.application import apply_theme
from qr_app.gui.localization import language
from qr_app.gui.window import MainWindow
from qr_app.services.history import HistoryStore


def main():
    evidence = Path(__file__).resolve().parents[1] / 'evidence'
    app = QApplication([])
    apply_theme(app)
    with TemporaryDirectory() as directory:
        folder = Path(directory)
        store = HistoryStore(folder / 'history.csv')
        window = MainWindow(store)
        window.show()
        window.text_input.setPlainText('Sugarplum_Fairy_Nightmare')
        QTest.mouseClick(window.generate_button, Qt.LeftButton)
        outcome = window.controller.outcome
        assert outcome.successful
        path = folder / 'sample.png'
        path.write_bytes(outcome.png)
        history_before = store.path.read_bytes()
        QTest.mouseClick(window.language_button, Qt.LeftButton)
        assert language.code == 'en'
        window.tabs.setCurrentIndex(2)
        QTest.qWait(200)
        window.grab().save(str(evidence / 'language-en-main.png'))
        window.resize(1020, 820)
        QTest.qWait(150)
        window.grab().save(str(evidence / 'language-en-compact.png'))
        window.resize(1220, 900)
        QTest.mouseClick(window.decode_button, Qt.LeftButton)
        decoder = window.controller.decode_dialog
        decoder.load_path(path)
        assert decoder.outcome.successful
        QTest.qWait(150)
        decoder.grab().save(str(evidence / 'language-en-decoder.png'))
        decoder.close()
        QTest.mouseClick(window.history_button, Qt.LeftButton)
        QTest.qWait(150)
        window.controller.history_dialog.grab().save(str(evidence / 'language-en-history.png'))
        window.controller.history_dialog.close()
        QTest.mouseClick(window.appearance_button, Qt.LeftButton)
        appearance = window.controller.appearance_dialog
        QTest.qWait(150)
        appearance.grab().save(str(evidence / 'language-en-appearance.png'))
        appearance.reject()
        assert store.path.read_bytes() == history_before
        assert window.controller.outcome is outcome
        QTest.mouseClick(window.language_button, Qt.LeftButton)
        QTest.qWait(150)
        window.grab().save(str(evidence / 'language-zh-main.png'))
        window.close()
    print('PASS: live EN/ZH switching, native desktop/dialog captures, unchanged QR result and history.')


if __name__ == '__main__':
    main()
