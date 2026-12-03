"""Separate, accessible image-decoding workspace with explicit copy/export actions."""

from pathlib import Path
from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QKeySequence, QPixmap, QShortcut
from PySide6.QtWidgets import QApplication, QFrame, QHBoxLayout, QSizePolicy, QToolTip, QVBoxLayout

from qr_app.core.encoder import matrix_text
from qr_app.services.decoding import decode_file
from qr_app.services.files import write_bytes
from qr_app.gui.localization import (
    QDialog, QFileDialog, QLabel, QPlainTextEdit, QPushButton,
    QTabWidget, QWidget, language,
)
from qr_app.i18n import message as tr


def choose_image_path(parent):
    path, _ = QFileDialog.getOpenFileName(parent, tr('导入二维码图片'), "", tr('图片 (*.png *.jpg *.jpeg *.bmp)'))
    return Path(path) if path else None


def choose_text_path(parent, trace=False):
    path, _ = QFileDialog.getSaveFileName(parent, tr('保存解码日志') if trace else tr('保存解码原文'),
                                         "decode_log.txt" if trace else "decoded.txt", tr('文本文件 (*.txt)'))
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
        self.setWindowTitle(tr('图片解码'))
        self.resize(1040, 660)
        self.setMinimumSize(900, 560)
        root = QHBoxLayout(self)
        root.setContentsMargins(20, 20, 20, 20)
        root.setSpacing(16)
        preview_panel, preview_layout = card()
        preview_panel.setFixedWidth(340)
        actions = QHBoxLayout()
        title = QLabel(tr('图片预览'))
        title.setObjectName("sectionTitle")
        actions.addWidget(title)
        actions.addStretch()
        self.import_button = QPushButton(tr('导入图片…'))
        self.import_button.setObjectName("primary")
        self.import_button.clicked.connect(self.import_image)
        actions.addWidget(self.import_button)
        preview_layout.addLayout(actions)
        self.preview = ImagePreview('PNG / JPEG / BMP')
        self.preview.setObjectName("decodePreview")
        self.preview.setAlignment(Qt.AlignCenter)
        self.preview.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Expanding)
        self.preview.setMinimumHeight(240)
        self.preview.setAccessibleName(tr('导入的二维码图片'))
        preview_layout.addWidget(self.preview, 1)
        self.path_label = QLabel(tr('尚未导入图片'))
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
        self.help_button.setAccessibleName(tr('解码说明'))
        explanation = tr('支持单个正视二维码：Version 1/2 · ECC L/M/Q/H · Byte / ISO-8859-1 · 掩码 0–7。\nPNG / JPEG / BMP；可识别 90° 整倍数旋转。请保留完整定位图案和清晰方形模块。') + '\n\n' + tr('复制和保存原文会保留空格、换行及原始字符。解码不会计入生成历史，也不会自动打开网址。')
        self.help_button.setToolTip(explanation)
        self.help_button.setAccessibleDescription(explanation)
        self.help_button.clicked.connect(lambda: QToolTip.showText(
            self.help_button.mapToGlobal(QPoint(0, self.help_button.height())), self.help_button.toolTip(), self.help_button))
        self.tabs.setCornerWidget(self.help_button, Qt.TopRightCorner)
        self.text = QPlainTextEdit()
        self.text.setAccessibleName(tr('解码原文'))
        self.text.setPlaceholderText(tr('导入二维码图片后显示原文。'))
        self.trace = QPlainTextEdit()
        self.trace.setAccessibleName(tr('解码日志'))
        self.matrix = QPlainTextEdit()
        self.matrix.setAccessibleName(tr('识别的二维码模块矩阵'))
        for widget in (self.text, self.trace, self.matrix):
            widget.setReadOnly(True)
        self.trace.setLineWrapMode(QPlainTextEdit.NoWrap)
        self.matrix.setLineWrapMode(QPlainTextEdit.NoWrap)
        for widget, title in ((self.text, tr('原文')), (self.trace, tr('日志')), (self.matrix, tr('矩阵'))):
            page = QWidget()
            page_layout = QVBoxLayout(page)
            page_layout.setContentsMargins(0, 16, 0, 0)
            page_layout.addWidget(widget)
            self.tabs.addTab(page, title)
        result_layout.addWidget(self.tabs, 1)
        self.summary = QLabel(tr('就绪 · 请选择二维码图片。'))
        self.summary.setObjectName("status")
        self.summary.setTextFormat(Qt.PlainText)
        self.summary.setWordWrap(True)
        self.summary.setAccessibleName(tr('解码状态'))
        result_layout.addWidget(self.summary)
        footer = QHBoxLayout()
        footer.setSpacing(10)
        self.copy_button = QPushButton(tr('复制原文'))
        self.copy_button.clicked.connect(self.copy_text)
        self.save_button = QPushButton(tr('保存原文'))
        self.save_button.clicked.connect(lambda: self.save(False))
        self.log_button = QPushButton(tr('导出日志'))
        self.log_button.clicked.connect(lambda: self.save(True))
        for button in (self.copy_button, self.save_button, self.log_button):
            button.setEnabled(False)
            footer.addWidget(button)
        footer.addStretch()
        self.close_button = QPushButton(tr('关闭'))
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
            self.preview.setPixmap(QPixmap.fromImage(outcome.thumbnail))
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
