"""Live translations for explicitly marked widget properties, without rebuilding UI.

Bindings retain their source message, not rendered widget text. Plain strings
(user input/results/paths) replace and remove any old binding. Signal blocking
prevents translating combo labels from invalidating a generated QR code.
"""

from weakref import WeakKeyDictionary

from PySide6 import QtWidgets as W
from PySide6.QtCore import QObject, Signal, QSignalBlocker
from PySide6.QtGui import QAction as QtAction
from shiboken6 import isValid

from qr_app.i18n import Message, render


class Language(QObject):
    changed = Signal()

    def __init__(self):
        super().__init__()
        self.code = 'zh'
        self.bindings = WeakKeyDictionary()

    def set(self, code):
        if code not in ('zh', 'en'):
            raise ValueError('Expected zh or en.')
        if self.code == code:
            return
        self.code = code
        for widget, properties in list(self.bindings.items()):
            if isValid(widget):
                with QSignalBlocker(widget):
                    for (setter, prefix), value in list(properties.items()):
                        getattr(widget, setter)(*prefix, value)
        self.changed.emit()

    def bind(self, widget, setter, value, prefix=()):
        properties = self.bindings.setdefault(widget, {})
        key = (setter, prefix)
        if isinstance(value, Message):
            properties[key] = value
        else:
            properties.pop(key, None)
        return render(value, self.code)


language = Language()


def display(value):
    return render(value, language.code)


class Localized:
    def __init__(self, *args, **kwargs):
        # Qt constructors do not call Python setter overrides.
        first = args[0] if args else None
        super().__init__(*(display(arg) if isinstance(arg, Message) else arg for arg in args), **kwargs)
        if isinstance(first, Message):
            self.setText(first)


def _translated_setter(name):
    def setter(self, value):
        getattr(super(Localized, self), name)(language.bind(self, name, value))
    return setter


for _name in ('setText', 'setPlainText', 'setWindowTitle', 'setTitle', 'setToolTip',
              'setAccessibleName', 'setAccessibleDescription', 'setPlaceholderText',
              'setSuffix', 'setNameFilter'):
    setattr(Localized, _name, _translated_setter(_name))


class QLabel(Localized, W.QLabel):
    def clear(self):
        self.setText('')
        super().clear()

    def setPixmap(self, pixmap):
        # A previously translated placeholder must not replace an image later.
        language.bind(self, 'setText', '')
        super().setPixmap(pixmap)


class QPushButton(Localized, W.QPushButton):
    pass


class QCheckBox(Localized, W.QCheckBox):
    pass


class QDialog(Localized, W.QDialog):
    pass


class QMainWindow(Localized, W.QMainWindow):
    pass


class QPlainTextEdit(Localized, W.QPlainTextEdit):
    def clear(self):
        language.bind(self, 'setPlainText', '')
        super().clear()


class QTextBrowser(Localized, W.QTextBrowser):
    pass


class QLineEdit(Localized, W.QLineEdit):
    pass


class QSpinBox(Localized, W.QSpinBox):
    pass


class QWidget(Localized, W.QWidget):
    pass


class QAction(Localized, QtAction):
    pass


class QTableView(Localized, W.QTableView):
    pass


class QTableWidget(Localized, W.QTableWidget):
    pass


class QComboBox(Localized, W.QComboBox):
    def addItem(self, text, userData=None):
        index = self.count()
        super().addItem(display(text), userData)
        self.setItemText(index, text)

    def setItemText(self, index, text):
        super().setItemText(index, language.bind(self, 'setItemText', text, (index,)))


class QTabWidget(Localized, W.QTabWidget):
    def addTab(self, widget, text):
        index = super().addTab(widget, display(text))
        self.setTabText(index, text)
        return index

    def setTabText(self, index, text):
        super().setTabText(index, language.bind(self, 'setTabText', text, (index,)))


class QMenu(Localized, W.QMenu):
    def __init__(self, text, parent=None):
        super().__init__(parent)
        self.setTitle(text)


class QMenuBar(W.QMenuBar):
    def addMenu(self, text):
        menu = QMenu(text, self)
        super().addMenu(menu)
        return menu


class QFormLayout(W.QFormLayout):
    def addRow(self, *args):
        if args and isinstance(args[0], Message):
            label = QLabel(args[0])
            if len(args) == 2 and isinstance(args[1], W.QWidget):
                label.setBuddy(args[1])
            args = (label, *args[1:])
        super().addRow(*args)


class QFileDialog(Localized, W.QFileDialog):
    def __init__(self, parent=None, caption=''):
        super().__init__(parent)
        # The native OS picker follows system language, not the app toggle.
        self.setOption(W.QFileDialog.DontUseNativeDialog, True)
        self.setWindowTitle(caption)

    @staticmethod
    def getOpenFileName(parent=None, caption='', directory='', filter=''):
        return W.QFileDialog.getOpenFileName(parent, display(caption), directory, display(filter),
                                           options=W.QFileDialog.DontUseNativeDialog)

    @staticmethod
    def getSaveFileName(parent=None, caption='', directory='', filter=''):
        return W.QFileDialog.getSaveFileName(parent, display(caption), directory, display(filter),
                                           options=W.QFileDialog.DontUseNativeDialog)


class QMessageBox:
    @staticmethod
    def warning(parent, title, text):
        return W.QMessageBox.warning(parent, display(title), display(text))


class QColorDialog:
    @staticmethod
    def getColor(initial, parent, title):
        return W.QColorDialog.getColor(initial, parent, display(title),
                                      options=W.QColorDialog.DontUseNativeDialog)
