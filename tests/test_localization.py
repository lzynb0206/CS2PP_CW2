"""Live switching must translate generated messages without changing user data."""

import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from pathlib import Path
import re
import tempfile
import unittest
from unittest.mock import patch

from PySide6 import QtWidgets as W
from PySide6.QtCore import Qt, QCoreApplication, QEvent
from PySide6.QtGui import QAction
from PySide6.QtTest import QTest

from qr_app.gui.application import apply_theme
from qr_app.gui.localization import language, display, QFileDialog
from qr_app.gui.window import MainWindow
from qr_app.i18n import message, render, CATALOG
from qr_app.services.history import HistoryStore

HAN = re.compile('[\u4e00-\u9fff]')


class LocalizationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = W.QApplication.instance() or W.QApplication([])
        apply_theme(cls.app)

    def setUp(self):
        language.set('zh')
        self.directory = tempfile.TemporaryDirectory()
        self.folder = Path(self.directory.name)
        self.store = HistoryStore(self.folder / 'history.csv')
        self.window = MainWindow(self.store)
        self.window.show()
        self.app.processEvents()

    def tearDown(self):
        self.window.close()
        self.window.deleteLater()
        QCoreApplication.sendPostedEvents(None, QEvent.DeferredDelete)
        language.set('zh')
        self.directory.cleanup()

    def click(self, button):
        QTest.mouseClick(button, Qt.LeftButton)
        self.app.processEvents()

    def generate(self, text='known'):
        self.window.text_input.setPlainText(text)
        self.click(self.window.generate_button)
        return self.window.controller.outcome

    def assertEnglish(self, root):
        """Inspect live labels, menus, tooltips, accessibility and model headings."""
        for widget in [root, *root.findChildren(W.QWidget), *root.findChildren(QAction)]:
            if widget is self.window.language_button:
                continue  # The return-to-Chinese control intentionally says 中文.
            for name in ('windowTitle', 'text', 'placeholderText', 'accessibleName', 'accessibleDescription', 'toolTip'):
                method = getattr(widget, name, None)
                if callable(method) and not isinstance(widget, W.QLineEdit):
                    value = method()
                    self.assertIsNone(HAN.search(value), (type(widget).__name__, name, value))
            if isinstance(widget, W.QComboBox):
                for i in range(widget.count()):
                    self.assertIsNone(HAN.search(widget.itemText(i)), widget.itemText(i))
            if isinstance(widget, W.QTabWidget):
                for i in range(widget.count()):
                    self.assertIsNone(HAN.search(widget.tabText(i)), widget.tabText(i))
            if isinstance(widget, W.QTableView) and widget.model() is not None:
                model = widget.model()
                for i in range(model.columnCount()):
                    self.assertIsNone(HAN.search(str(model.headerData(i, Qt.Horizontal))))

    def test_switch_keeps_input_selection_result_and_history_and_removes_warning(self):
        text = ' ¡\u00a0ñ\n '
        self.window.version_selector.setCurrentIndex(2)
        self.window.ecc_selector.setCurrentIndex(4)
        self.window.mask_selector.setCurrentIndex(4)
        outcome = self.generate(text)
        cursor = self.window.text_input.textCursor()
        cursor.setPosition(1)
        self.window.text_input.setTextCursor(cursor)
        self.window.tabs.setCurrentIndex(2)
        before = self.store.path.read_bytes()
        self.click(self.window.language_button)
        self.assertEqual(language.code, 'en')
        self.assertEnglish(self.window)
        self.assertEqual(self.window.input_text(), text)
        self.assertEqual(self.window.text_input.textCursor().position(), 1)
        self.assertIs(self.window.controller.outcome, outcome)
        self.assertEqual((self.window.version_selector.currentData(), self.window.ecc_selector.currentData(), self.window.mask_selector.currentData()), (2, 'H', 3))
        self.assertEqual(self.window.tabs.currentIndex(), 2)
        self.assertEqual(self.store.path.read_bytes(), before)
        self.assertTrue(self.window.preview.has_image)
        self.assertIn('bytes', self.window.capacity.text())
        self.assertFalse(any('扫描前请检查目标链接' in label.text() for label in self.window.findChildren(W.QLabel)))
        self.click(self.window.language_button)
        self.assertEqual(self.window.generate_button.text(), '生成二维码')
        self.assertIn('字节', self.window.capacity.text())
        self.assertIs(self.window.controller.outcome, outcome)

    def test_open_dialogs_translate_and_new_dialogs_inherit_language(self):
        self.generate()
        for button in (self.window.information_button, self.window.history_button, self.window.decode_button, self.window.large_preview_button):
            self.click(button)
        self.window.mask_scores.expand()
        self.click(self.window.language_button)
        self.assertEnglish(self.window)
        controller = self.window.controller
        self.assertIn('Getting started', controller.information_dialog.text.toPlainText())
        self.assertEqual(controller.history_dialog.table.model().data(controller.history_dialog.table.model().index(0,1)), 'Success')
        self.click(self.window.appearance_button)
        appearance = controller.appearance_dialog
        self.assertEnglish(appearance)
        appearance.foreground.setText('#ffffff')
        self.assertIn('Inverted', appearance.feedback.text())
        self.assertFalse(appearance.apply_button.isEnabled())
        language.set('zh')
        self.assertIn('反色', appearance.feedback.text())
        appearance.reject()
        self.app.processEvents()
        QCoreApplication.sendPostedEvents(None, QEvent.DeferredDelete)
        language.set('en')  # Deleted dialog bindings must be harmless.
        self.window.text_input.clear()
        language.set('zh')
        self.assertEqual(self.window.trace.toPlainText(), '')  # No stale log resurrection.

    def test_errors_and_exports_follow_language_but_csv_and_user_text_do_not(self):
        self.generate('a' * 33)
        before = self.store.path.read_bytes()
        self.click(self.window.language_button)
        self.assertIn('Capacity exceeded', self.window.status.text())
        self.assertIsNone(HAN.search(self.window.status.text()))
        self.assertIsNone(HAN.search(self.window.trace.toPlainText()))
        path = self.folder / 'trace.txt'
        with patch('qr_app.gui.controller.choose_export_path', return_value=path):
            self.click(self.window.save_log_button)
        self.assertIsNone(HAN.search(path.read_text()))
        self.assertEqual(self.store.path.read_bytes(), before)
        self.click(self.window.history_button)
        history = self.window.controller.history_dialog
        history.table.selectRow(0)
        self.assertIsNone(HAN.search(history.details.toPlainText()))
        self.assertIn('Capacity exceeded', history.table.model().data(history.table.model().index(0,9)))
        language.set('zh')
        self.assertIn('容量不足', history.details.toPlainText())
        language.set('en')
        self.generate('成功')  # A user string identical to a translation key stays raw.
        self.assertEqual(self.window.input_text(), '成功')
        self.assertIn(repr('成功'), self.window.trace.toPlainText())
        self.assertEqual(self.store.read().iloc[-1]['text'], '成功')
        self.assertIn('成功', history.table.model().data(history.table.model().index(0,2)))
        with patch('qr_app.gui.controller.choose_export_path', return_value=path), patch('qr_app.gui.controller.export_log', side_effect=OSError('disk full')), patch('qr_app.gui.controller.QMessageBox.warning') as warning:
            self.click(self.window.save_log_button)
        self.assertIn('Save failed', display(warning.call_args.args[1]))
        self.assertIn('disk full', self.window.status.text())

    def test_decoder_switch_keeps_image_and_raw_text_and_translates_failures(self):
        text = ' ¡\u00a0ñ\n '
        outcome = self.generate(text)
        path = self.folder / 'code.png'
        path.write_bytes(outcome.png)
        self.click(self.window.decode_button)
        dialog = self.window.controller.decode_dialog
        dialog.load_path(path)
        before = self.store.path.read_bytes()
        decoded = dialog.outcome
        self.click(self.window.language_button)
        self.assertEnglish(dialog)
        self.assertIs(dialog.outcome, decoded)
        self.assertFalse(dialog.preview.pixmap().isNull())
        self.assertIsNone(HAN.search(dialog.trace.toPlainText()))
        self.assertIn('Decoded', dialog.summary.text())
        dialog.copy_text()
        self.assertEqual(self.app.clipboard().text(), text)
        exported = self.folder / 'decode.txt'
        with patch('qr_app.gui.decoding.choose_text_path', return_value=exported):
            dialog.save(True)
        self.assertIsNone(HAN.search(exported.read_text()))
        dialog.load_path(self.folder / 'missing.png')
        self.assertIn('does not exist', dialog.summary.text())
        self.assertIsNone(HAN.search(dialog.trace.toPlainText()))
        language.set('zh')
        self.assertIn('图片不存在', dialog.summary.text())
        self.assertEqual(dialog.text.toPlainText(), '')
        self.assertEqual(self.store.path.read_bytes(), before)

    def test_dialog_picker_and_catalog_parameters(self):
        language.set('en')
        dialog = QFileDialog(self.window, message('保存二维码图片'))
        dialog.setNameFilter(message('PNG 图片 (*.png)'))
        self.assertTrue(dialog.testOption(W.QFileDialog.DontUseNativeDialog))
        self.assertEqual(dialog.windowTitle(), 'Save QR image')
        self.assertEqual(dialog.nameFilters(), ['PNG images (*.png)'])
        self.assertEnglish(dialog)
        from string import Formatter
        def fields(text):
            return sorted((name, spec, conversion) for _, name, spec, conversion in Formatter().parse(text) if name is not None)
        for source, translated in CATALOG.items():
            self.assertEqual(fields(source), fields(translated), source)
        # Plain input that happens to match a message is never translated.
        self.assertEqual(render('成功', 'en'), '成功')
        self.assertEqual(render(message('成功'), 'en'), 'Success')
