"""Separate, accessible image-decoding workspace with explicit copy/export actions."""

from pathlib import Path
from PyQt5.QtCore import QPoint, Qt
from PyQt5.QtGui import QKeySequence, QPixmap
from PyQt5.QtWidgets import (
    QApplication, QDialog, QFileDialog, QFrame, QHBoxLayout, QLabel, QPlainTextEdit,
    QPushButton, QShortcut, QSizePolicy, QTabWidget, QToolTip, QVBoxLayout, QWidget,
)

from qr_app.core.encoder import matrix_text
from qr_app.services.decoding import decode_file
from qr_app.services.files import write_bytes


def choose_image_path(parent):
    path, _ = QFileDialog.getOpenFileName(
        parent, 'Import QR image', '', 'Images (*.png *.jpg *.jpeg *.bmp)',
        options=QFileDialog.DontUseNativeDialog)
    return Path(path) if path else None


def choose_text_path(parent):
    path, _ = QFileDialog.getSaveFileName(
        parent, 'Save decoded text', 'decoded.txt', 'Text files (*.txt)',
        options=QFileDialog.DontUseNativeDialog)
    return Path(path) if path else None


class ImagePreview(QLabel):
    """Fit the original thumbnail to the available space without cropping it."""
    def __init__(self, text):
        super().__init__(text)
        self._source = QPixmap()

    def setPixmap(self, pixmap):
        self._source = QPixmap(pixmap)
        self.refresh_image()

    def clear(self):
        self._source = QPixmap()
        super().clear()

    def refresh_image(self):
        if not self._source.isNull():
            super().setPixmap(self._source.scaled(max(1, self.width() - 24), max(1, self.height() - 24),
                                                  Qt.KeepAspectRatio, Qt.SmoothTransformation))

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.refresh_image()


def card():
    frame = QFrame()
    frame.setObjectName("panel")
    layout = QVBoxLayout(frame)
    layout.setContentsMargins(20, 20, 20, 20)
    layout.setSpacing(16)
    return frame, layout


class DecodeDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.outcome = None
        self.setWindowTitle('Decode image')
        self.resize(1040, 660)
        self.setMinimumSize(900, 560)
        root = QHBoxLayout(self)
        root.setContentsMargins(20, 20, 20, 20)
        root.setSpacing(16)
        preview_panel, preview_layout = card()
        preview_panel.setFixedWidth(340)
        actions = QHBoxLayout()
        title = QLabel('Image preview')
        title.setObjectName("sectionTitle")
        actions.addWidget(title)
        actions.addStretch()
        self.import_button = QPushButton('Import image…')
        self.import_button.setObjectName("primary")
        self.import_button.clicked.connect(self.import_image)
        actions.addWidget(self.import_button)
        preview_layout.addLayout(actions)
        self.preview = ImagePreview('PNG / JPEG / BMP')
        self.preview.setObjectName("decodePreview")
        self.preview.setAlignment(Qt.AlignCenter)
        self.preview.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Expanding)
        self.preview.setMinimumHeight(240)
        self.preview.setAccessibleName('Imported QR image')
        preview_layout.addWidget(self.preview, 1)
        self.path_label = QLabel('No image imported')
        self.path_label.setObjectName("muted")
        self.path_label.setTextFormat(Qt.PlainText)
        self.path_label.setWordWrap(True)
        preview_layout.addWidget(self.path_label)
        root.addWidget(preview_panel)
        result_panel, result_layout = card()
        self.tabs = QTabWidget()
        self.tabs.setObjectName("detailsTabs")
        self.help_button = QPushButton('?')
        self.help_button.setObjectName("hintButton")
        self.help_button.setAccessibleName('Decoding help')
        explanation = (
            'Single front-facing QR code: Version 1/2 · ECC L/M/Q/H · Byte / ISO-8859-1 · masks 0–7.\n'
            'PNG / JPEG / BMP; rotations in multiples of 90° are supported. '
            'Keep intact finder patterns and clear square modules.\n\n'
            'Copying and saving preserve spaces, line breaks and original characters. '
            'Decoding does not add generation history or open URLs automatically.'
        )
        self.help_button.setToolTip(explanation)
        self.help_button.setAccessibleDescription(explanation)
        self.help_button.clicked.connect(lambda: QToolTip.showText(
            self.help_button.mapToGlobal(QPoint(0, self.help_button.height())), self.help_button.toolTip(), self.help_button))
        self.tabs.setCornerWidget(self.help_button, Qt.TopRightCorner)
        self.text = QPlainTextEdit()
        self.text.setAccessibleName('Decoded text')
        self.text.setPlaceholderText('Import a QR image to see its text.')
        self.trace = QPlainTextEdit()
        self.trace.setAccessibleName('Decoding log')
        self.matrix = QPlainTextEdit()
        self.matrix.setAccessibleName('Detected QR module matrix')
        for widget in (self.text, self.trace, self.matrix):
            widget.setReadOnly(True)
        self.trace.setLineWrapMode(QPlainTextEdit.NoWrap)
        self.matrix.setLineWrapMode(QPlainTextEdit.NoWrap)
        for widget, title in ((self.text, 'Text'), (self.trace, 'Log'), (self.matrix, 'Matrix')):
            page = QWidget()
            page_layout = QVBoxLayout(page)
            page_layout.setContentsMargins(0, 16, 0, 0)
            page_layout.addWidget(widget)
            self.tabs.addTab(page, title)
        result_layout.addWidget(self.tabs, 1)
        self.summary = QLabel('Ready · choose a QR image.')
        self.summary.setObjectName("status")
        self.summary.setTextFormat(Qt.PlainText)
        self.summary.setWordWrap(True)
        self.summary.setAccessibleName('Decoding status')
        result_layout.addWidget(self.summary)
        footer = QHBoxLayout()
        footer.setSpacing(10)
        self.copy_button = QPushButton('Copy text')
        self.copy_button.clicked.connect(self.copy_text)
        self.save_button = QPushButton('Save text')
        self.save_button.clicked.connect(self.save)
        for button in (self.copy_button, self.save_button):
            button.setEnabled(False)
            footer.addWidget(button)
        footer.addStretch()
        self.close_button = QPushButton('Close')
        self.close_button.setObjectName("quiet")
        self.close_button.clicked.connect(self.close)
        footer.addWidget(self.close_button)
        result_layout.addLayout(footer)
        root.addWidget(result_panel, 1)
        shortcut = QShortcut(QKeySequence.Open, self)
        shortcut.activated.connect(self.import_image)
        self.import_button.setFocus()

    def import_image(self):
        path = choose_image_path(self)
        if path is not None:
            self.load_path(path)

    def load_path(self, path):
        """Clear stale success before every attempted import, retain partial trace."""
        self.outcome = None
        for widget in (self.text, self.trace, self.matrix):
            widget.clear()
        self.preview.clear()
        self.preview.setText('Reading image…')
        for button in (self.copy_button, self.save_button):
            button.setEnabled(False)
        self.path_label.setText(Path(path).name)
        self.path_label.setToolTip(str(path))
        self.outcome = decode_file(path)
        outcome = self.outcome
        self.trace.setPlainText(outcome.log.message())
        if outcome.thumbnail is not None:
            self.preview.setPixmap(QPixmap.fromImage(outcome.thumbnail))
        else:
            self.preview.setText('Unable to display image')
        if not outcome.successful:
            self.summary.setText('Decoding failed · ' + outcome.error)
            self.tabs.setCurrentIndex(1)
            return
        result = outcome.result
        self.text.setPlainText(result.text)
        self.matrix.setPlainText(matrix_text(result.matrix))
        self.tabs.setCurrentIndex(0)
        self.summary.setText(
            f'Decoded · Version {result.version} / ECC {result.ecc_level} / '
            f'mask {result.mask} / {len(result.payload)} bytes\n'
            f'Corrected {len(result.corrected_positions)} codewords; '
            f'format bit differences {result.format_distances[0]} / {result.format_distances[1]}.'
        )
        self.copy_button.setEnabled(True)
        self.save_button.setEnabled(True)

    def copy_text(self):
        if self.outcome and self.outcome.successful:
            # QPlainTextEdit normalizes NBSP/newline display; use the original result.
            QApplication.clipboard().setText(self.outcome.result.text)

    def save(self):
        if self.outcome is None or not self.outcome.successful:
            return
        path = choose_text_path(self)
        if path is None:
            return
        content = self.outcome.result.text
        try:
            write_bytes(path, content.encode("utf-8"))
        except OSError as exc:
            self.summary.setText(f'Save failed · {exc}')
            return
        self.summary.setText(f'Saved · {path}')
