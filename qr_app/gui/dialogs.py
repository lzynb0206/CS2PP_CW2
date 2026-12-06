"""Native export dialogs and user-facing information; no browser components."""

from pathlib import Path
from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import QFrame, QGridLayout, QHBoxLayout, QScrollArea, QVBoxLayout

from qr_app.gui.localization import QDialog, QFileDialog, QLabel, QPushButton, QWidget
from qr_app.i18n import message as tr

INFORMATION_SECTIONS = (
    (tr('使用方法'), tr('输入文字，点击「生成二维码」，再保存 PNG；载入样例会直接生成。\n「生成过程」可逐步查看编码；「图片解码」可恢复原文。')),
    (tr('数据表示'), tr('文字按 ISO-8859-1 转为字节，再用 Byte Mode 编码成二维码；矩阵中 0 为浅色、1 为深色。\n支持 Version 1/2、L/M/Q/H 纠错，可恢复部分损坏；纠错不等于加密。')),
    (tr('输入处理'), tr('空输入、超出容量或不支持的字符会报错；空格和换行原样保留。\n输入与日志只作为文本显示。修改输入或编码参数后需重新生成。')),
    (tr('数据与安全'), tr('每次生成（含失败）会将原文与结果保存为本机未加密的历史记录，不会自动上传或同步。\n清空输入不会删除历史；关闭程序后可删除历史文件，位置见 README。\n勿输入密码等敏感信息。二维码可能包含钓鱼链接，打开前请核对目标网址。')),
)


class InformationDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr('Information · 使用说明'))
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
        self.close_button = QPushButton(tr("关闭"))
        self.close_button.clicked.connect(self.reject)
        buttons.addWidget(self.close_button)
        layout.addLayout(buttons)


def choose_export_path(parent) -> Path | None:
    """Qt supplies suffix handling and an overwrite confirmation before accepting."""
    dialog = QFileDialog(parent, tr('保存二维码图片'))
    dialog.setAcceptMode(QFileDialog.AcceptSave)
    dialog.setFileMode(QFileDialog.AnyFile)
    dialog.setNameFilter(tr('PNG 图片 (*.png)'))
    dialog.setDefaultSuffix("png")
    dialog.selectFile("qr.png")
    if dialog.exec_() != QDialog.Accepted:
        return None
    return Path(dialog.selectedFiles()[0])
