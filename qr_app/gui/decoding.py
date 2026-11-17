"""Separate, accessible image-decoding workspace with explicit copy/export actions."""

from pathlib import Path
from PySide6.QtCore import Qt
from PySide6.QtGui import QKeySequence, QPixmap, QShortcut
from PySide6.QtWidgets import QApplication, QHBoxLayout, QVBoxLayout

from qr_app.core.encoder import matrix_text
from qr_app.services.decoding import decode_file
from qr_app.services.files import write_bytes
from qr_app.gui.localization import (
    QDialog, QFileDialog, QLabel, QPlainTextEdit, QPushButton,
    QTabWidget, language,
)
from qr_app.i18n import message as tr


def choose_image_path(parent):
    path, _ = QFileDialog.getOpenFileName(parent, tr('导入二维码图片'), "", tr('图片 (*.png *.jpg *.jpeg *.bmp)'))
    return Path(path) if path else None


def choose_text_path(parent, trace=False):
    path, _ = QFileDialog.getSaveFileName(parent, tr('保存解码日志') if trace else tr('保存解码原文'),
                                         "decode_log.txt" if trace else "decoded.txt", tr('文本文件 (*.txt)'))
    return Path(path) if path else None


class DecodeDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.outcome = None
        self.setWindowTitle(tr('图片解码 · QR 工作台'))
        self.resize(1040, 740)
        self.setMinimumSize(780, 600)
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 22, 24, 20)
        root.setSpacing(14)
        title = QLabel(tr('从二维码图片恢复文字'))
        title.setObjectName("appTitle")
        root.addWidget(title)
        hint = QLabel(tr('支持单个正视二维码：Version 1/2 · ECC L/M/Q/H · Byte / ISO-8859-1 · 掩码 0–7。\nPNG / JPEG / BMP；可识别 90° 整倍数旋转。请保留完整定位图案和清晰方形模块。'))
        hint.setObjectName("muted")
        hint.setWordWrap(True)
        root.addWidget(hint)
        actions = QHBoxLayout()
        self.import_button = QPushButton(tr('导入图片…'))
        self.import_button.setObjectName("primary")
        self.import_button.clicked.connect(self.import_image)
        actions.addWidget(self.import_button)
        self.path_label = QLabel(tr('尚未导入图片'))
        self.path_label.setTextFormat(Qt.PlainText)
        self.path_label.setWordWrap(True)
        actions.addWidget(self.path_label, 1)
        root.addLayout(actions)
        body = QHBoxLayout()
        self.preview = QLabel(tr('图片预览'))
        self.preview.setAlignment(Qt.AlignCenter)
        self.preview.setFixedWidth(280)
        self.preview.setMinimumHeight(280)
        self.preview.setAccessibleName(tr('导入的二维码图片'))
        body.addWidget(self.preview)
        self.tabs = QTabWidget()
        self.text = QPlainTextEdit()
        self.text.setAccessibleName(tr('解码原文'))
        self.text.setPlaceholderText(tr('导入后在这里显示原文，可复制或保存为 UTF-8 文本。'))
        self.trace = QPlainTextEdit()
        self.trace.setAccessibleName(tr('解码日志'))
        self.matrix = QPlainTextEdit()
        self.matrix.setAccessibleName(tr('识别的二维码模块矩阵'))
        for widget in (self.text, self.trace, self.matrix):
            widget.setReadOnly(True)
        self.trace.setLineWrapMode(QPlainTextEdit.NoWrap)
        self.matrix.setLineWrapMode(QPlainTextEdit.NoWrap)
        self.tabs.addTab(self.text, tr('解码原文'))
        self.tabs.addTab(self.trace, tr('解码日志'))
        self.tabs.addTab(self.matrix, tr('识别模块'))
        body.addWidget(self.tabs, 1)
        root.addLayout(body, 1)
        self.summary = QLabel(tr('就绪 · 请选择二维码图片。'))
        self.summary.setTextFormat(Qt.PlainText)
        self.summary.setWordWrap(True)
        self.summary.setAccessibleName(tr('解码状态'))
        root.addWidget(self.summary)
        note = QLabel(tr('复制和保存原文会保留空格、换行及原始字符。解码不会计入生成历史，也不会自动打开网址。'))
        note.setObjectName("muted")
        note.setWordWrap(True)
        root.addWidget(note)
        footer = QHBoxLayout()
        self.copy_button = QPushButton(tr('复制原文'))
        self.copy_button.clicked.connect(self.copy_text)
        self.save_button = QPushButton(tr('保存原文'))
        self.save_button.clicked.connect(lambda: self.save(False))
        self.log_button = QPushButton(tr('导出解码日志'))
        self.log_button.clicked.connect(lambda: self.save(True))
        for button in (self.copy_button, self.save_button, self.log_button):
            button.setEnabled(False)
            footer.addWidget(button)
        footer.addStretch()
        close = QPushButton(tr('关闭'))
        close.clicked.connect(self.close)
        footer.addWidget(close)
        root.addLayout(footer)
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
        self.preview.setText(tr('正在读取图片…'))
        for button in (self.copy_button, self.save_button, self.log_button):
            button.setEnabled(False)
        self.path_label.setText(Path(path).name)
        self.path_label.setToolTip(str(path))
        self.outcome = decode_file(path)
        outcome = self.outcome
        self.trace.setPlainText(outcome.log.message())
        self.log_button.setEnabled(True)
        if outcome.thumbnail is not None:
            self.preview.setPixmap(QPixmap.fromImage(outcome.thumbnail).scaled(280, 320, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        else:
            self.preview.setText(tr('无法显示图片'))
        if not outcome.successful:
            self.summary.setText(tr('解码失败 · ') + outcome.error)
            self.tabs.setCurrentIndex(1)
            return
        result = outcome.result
        self.text.setPlainText(result.text)
        self.matrix.setPlainText(matrix_text(result.matrix))
        self.tabs.setCurrentIndex(0)
        self.summary.setText(tr('解码成功 · Version {p0} / ECC {p1} / 掩码 {p2} / {p3} 字节\n已纠正 {p4} 个码字；两份格式位差异 {p5} / {p6}。', p0=result.version, p1=result.ecc_level, p2=result.mask, p3=len(result.payload), p4=len(result.corrected_positions), p5=result.format_distances[0], p6=result.format_distances[1]))
        self.copy_button.setEnabled(True)
        self.save_button.setEnabled(True)

    def copy_text(self):
        if self.outcome and self.outcome.successful:
            # QPlainTextEdit normalizes NBSP/newline display; use the original result.
            QApplication.clipboard().setText(self.outcome.result.text)

    def save(self, trace=False):
        if self.outcome is None or (not trace and not self.outcome.successful):
            return
        path = choose_text_path(self, trace)
        if path is None:
            return
        content = self.outcome.log.text(language.code) if trace else self.outcome.result.text
        try:
            write_bytes(path, content.encode("utf-8"))
        except OSError as exc:
            self.summary.setText(tr('保存失败 · {p0}', p0=exc))
            return
        self.summary.setText(tr('已保存 · {p0}', p0=path))
