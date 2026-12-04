"""Native export dialogs and user-facing information; no browser components."""

from pathlib import Path
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QGridLayout, QHBoxLayout, QScrollArea, QVBoxLayout

from qr_app.gui.localization import QDialog, QFileDialog, QLabel, QPushButton, QWidget
from qr_app.i18n import message as tr

INFORMATION_SECTIONS = (
    (tr('使用方法'), tr('输入文字，点击「生成二维码」，再保存 PNG 或日志；载入样例会直接生成。\n「图片解码」可从二维码图片恢复原文。')),
    (tr('数据表示'), tr('文字按 ISO-8859-1 转为字节，再用 Byte Mode 编码成二维码；矩阵中 0 为浅色、1 为深色。\n支持 Version 1/2、L/M/Q/H 纠错，可恢复部分损坏；纠错不等于加密。')),
    (tr('输入处理'), tr('空输入、超出容量或不支持的字符会报错；空格和换行原样保留。\n输入与日志只作为文本显示。修改输入或编码参数后需重新生成。')),
    (tr('隐私与安全'), tr('数据在本机处理；生成历史会在本地保存输入原文，清除输入不会删除历史。\n分享二维码或日志前请检查敏感内容；扫码时先核对网址，谨防钓鱼链接。')),
)


class InformationDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr('Information · 使用说明'))
        self.resize(900, 600)
        self.setMinimumSize(800, 520)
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
            grid.addWidget(panel, index // 2, index % 2)
        for index in range(2):
            grid.setColumnStretch(index, 1)
            grid.setRowStretch(index, 1)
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
        self.close_button = QPushButton(tr("关闭"))
        self.close_button.clicked.connect(self.reject)
        buttons.addWidget(self.close_button)
        layout.addLayout(buttons)


def choose_export_path(parent, image: bool) -> Path | None:
    """Qt supplies suffix handling and an overwrite confirmation before accepting."""
    dialog = QFileDialog(parent, tr('保存二维码图片') if image else tr('保存编码日志'))
    dialog.setAcceptMode(QFileDialog.AcceptSave)
    dialog.setFileMode(QFileDialog.AnyFile)
    dialog.setNameFilter(tr('PNG 图片 (*.png)') if image else tr('文本日志 (*.txt)'))
    dialog.setDefaultSuffix("png" if image else "txt")
    dialog.selectFile("qr.png" if image else "qr_log.txt")
    if dialog.exec() != QDialog.Accepted:
        return None
    return Path(dialog.selectedFiles()[0])
