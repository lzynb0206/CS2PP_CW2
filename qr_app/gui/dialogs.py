"""Native export dialogs and user-facing information; no browser components."""

from pathlib import Path
from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import (
    QDialog, QFileDialog, QFrame, QGridLayout, QHBoxLayout, QLabel, QPushButton, QScrollArea,
    QVBoxLayout, QWidget,
)


INFORMATION_SECTIONS = (
    ('Getting started', 'Enter text, generate a QR code, then save the PNG. Loading a sample generates immediately.\nProcess explains each encoding step; Decode image recovers the original text.'),
    ('Data representation', 'Text becomes ISO-8859-1 bytes and is encoded in Byte mode. Matrix values 0 and 1 represent light and dark modules.\nSupports Version 1/2 and L/M/Q/H error correction to recover some damage. Error correction is not encryption.'),
    ('Input handling', 'Empty input, unsupported characters and excess length produce errors. Spaces and line breaks are preserved.\nInput and logs are displayed as plain text. Generate again after changing the input or encoding settings.'),
    ('Data and safety', 'Every generation attempt, including failures, saves the input and result in unencrypted local history. It is not automatically uploaded or synced.\nClearing input does not delete history. Close the app before deleting the history file; see README for its location.\nDo not enter passwords or other sensitive data. QR codes may contain phishing links; check the destination before opening it.'),
)


class InformationDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle('Information · help')
        self.resize(820, 680)
        self.setMinimumSize(720, 480)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(16)
        content = QWidget()
        grid = QGridLayout(content)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setSpacing(16)
        self.section_labels = []
        for index, (title, body) in enumerate(INFORMATION_SECTIONS):
            panel = QFrame()
            panel.setObjectName("panel")
            section = QVBoxLayout(panel)
            section.setContentsMargins(20, 20, 20, 20)
            section.setSpacing(12)
            heading = QLabel(title)
            heading.setObjectName("sectionTitle")
            text = QLabel(body)
            text.setTextFormat(Qt.PlainText)
            text.setWordWrap(True)
            text.setAlignment(Qt.AlignTop | Qt.AlignLeft)
            text.setTextInteractionFlags(Qt.TextSelectableByMouse | Qt.TextSelectableByKeyboard)
            text.setAccessibleName(title)
            section.addWidget(heading)
            section.addWidget(text, 1)
            self.section_labels.extend((heading, text))
            grid.addWidget(panel, index, 0)
            grid.setRowStretch(index, 1)
        grid.setColumnStretch(0, 1)
        scroll = QScrollArea()
        scroll.setObjectName("inputScroll")
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.NoFrame)
        scroll.setWidget(content)
        content.setAutoFillBackground(False)
        scroll.viewport().setAutoFillBackground(False)
        layout.addWidget(scroll, 1)
        buttons = QHBoxLayout()
        buttons.addStretch()
        self.close_button = QPushButton('Close')
        self.close_button.clicked.connect(self.reject)
        buttons.addWidget(self.close_button)
        layout.addLayout(buttons)


def choose_export_path(parent) -> Path | None:
    """Qt supplies suffix handling and an overwrite confirmation before accepting."""
    dialog = QFileDialog(parent, 'Save QR image')
    dialog.setOption(QFileDialog.DontUseNativeDialog, True)
    dialog.setAcceptMode(QFileDialog.AcceptSave)
    dialog.setFileMode(QFileDialog.AnyFile)
    dialog.setNameFilter('PNG images (*.png)')
    dialog.setDefaultSuffix("png")
    dialog.selectFile("qr.png")
    if dialog.exec_() != QDialog.Accepted:
        return None
    return Path(dialog.selectedFiles()[0])
