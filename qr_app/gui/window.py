"""Native workbench layout. User actions are connected in the controller."""

from PySide6.QtCore import Qt
from PySide6.QtGui import QAction, QFontDatabase, QKeySequence
from PySide6.QtWidgets import (
    QComboBox, QFrame, QHBoxLayout, QLabel, QMainWindow, QPlainTextEdit,
    QPushButton, QScrollArea, QSizePolicy, QSplitter, QTabWidget, QVBoxLayout, QWidget,
)

from qr_app import __version__
from qr_app.core.encoder import DEMO_TEXTS
from qr_app.gui.controller import WorkbenchController
from qr_app.gui.preview import QRPreview


def label(text: str, name: str = "", wrap: bool = False) -> QLabel:
    widget = QLabel(text)
    widget.setTextFormat(Qt.PlainText)
    widget.setWordWrap(wrap)
    if name:
        widget.setObjectName(name)
    return widget


def panel() -> tuple[QFrame, QVBoxLayout]:
    frame = QFrame()
    frame.setObjectName("panel")
    layout = QVBoxLayout(frame)
    layout.setContentsMargins(22, 20, 22, 20)
    layout.setSpacing(14)
    return frame, layout


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"QR 工作台 · {__version__}")
        self.resize(1220, 900)
        self.setMinimumSize(1020, 820)
        self.setObjectName("mainWindow")
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(26, 20, 26, 18)
        root.setSpacing(18)
        header = QHBoxLayout()
        title = QVBoxLayout()
        title.addWidget(label("QR 工作台", "appTitle"))
        title.addWidget(label("CS2PP  /  二维码生成与编码检查", "muted"))
        header.addLayout(title)
        header.addStretch()
        header.addWidget(label("●  本地运行", "online"))
        header.addSpacing(16)
        version = label(f"v{__version__}", "version")
        version.setFixedHeight(30)
        header.addWidget(version)
        root.addLayout(header)

        body = QHBoxLayout()
        body.setSpacing(18)
        input_panel, inputs = panel()
        inputs.setSpacing(9)
        inputs.addWidget(label("01  /  编码输入", "sectionTitle"))
        text_label = label("文字或短网址")
        self.text_input = QPlainTextEdit()
        self.text_input.setObjectName("textInput")
        self.text_input.setPlaceholderText("输入文字，例如 known")
        self.text_input.setAccessibleName("待编码文字")
        self.text_input.setFixedHeight(90)
        text_label.setBuddy(self.text_input)
        inputs.addWidget(text_label)
        inputs.addWidget(self.text_input)
        self.capacity = label("0 / 17 字节", "muted")
        inputs.addWidget(self.capacity)
        inputs.addWidget(label("使用 ISO-8859-1 字符集，不支持中文和希腊字母。输入中的空格会被保留。", "muted", True))
        self.generate_button = QPushButton("生成二维码")
        self.generate_button.setObjectName("primary")
        self.generate_button.setMinimumHeight(42)
        inputs.addWidget(self.generate_button)
        self.clear_button = QPushButton("清除输入与结果")
        inputs.addWidget(self.clear_button)
        inputs.addSpacing(8)
        inputs.addWidget(label("指定样例", "sectionTitle"))
        self.samples = QComboBox()
        self.samples.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.samples.setMinimumContentsLength(12)
        self.samples.setAccessibleName("作业指定样例")
        for index, sample in enumerate(DEMO_TEXTS, start=1):
            self.samples.addItem(f"{index:02}  {sample}", sample)
        inputs.addWidget(self.samples)
        self.load_sample_button = QPushButton("载入样例")
        inputs.addWidget(self.load_sample_button)
        inputs.addStretch()
        inputs.addWidget(label("扫描前请检查目标链接。二维码可能包含钓鱼网址；不要在输入或日志中分享敏感信息。", "warning", True))
        self.information_button = QPushButton("Information · 使用说明")
        inputs.addWidget(self.information_button)
        input_scroll = QScrollArea()
        input_scroll.setObjectName("inputScroll")
        input_scroll.setWidgetResizable(True)
        input_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        input_scroll.setFixedWidth(320)
        input_scroll.setFrameShape(QFrame.NoFrame)
        input_scroll.setWidget(input_panel)
        body.addWidget(input_scroll)

        output_splitter = QSplitter(Qt.Vertical)
        output_splitter.setChildrenCollapsible(False)
        preview_panel, preview_layout = panel()
        preview_panel.setMinimumHeight(360)
        preview_header = QHBoxLayout()
        preview_header.addWidget(label("02  /  二维码预览", "sectionTitle"))
        preview_header.addStretch()
        self.result_badge = label("等待输入", "resultBadge")
        preview_header.addWidget(self.result_badge)
        preview_layout.addLayout(preview_header)
        self.preview = QRPreview()
        self.preview.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        preview_layout.addWidget(self.preview, 1)
        footer = QHBoxLayout()
        footer.addWidget(label("VERSION 1   /   ECC L   /   MASK 0", "spec"))
        footer.addStretch()
        self.save_image_button = QPushButton("保存 PNG")
        self.save_image_button.setEnabled(False)
        footer.addWidget(self.save_image_button)
        preview_layout.addLayout(footer)
        output_splitter.addWidget(preview_panel)

        log_panel, log_layout = panel()
        log_panel.setMinimumHeight(235)
        log_header = QHBoxLayout()
        log_header.addWidget(label("03  /  运行检查", "sectionTitle"))
        log_header.addStretch()
        self.save_log_button = QPushButton("导出日志")
        self.save_log_button.setEnabled(False)
        log_header.addWidget(self.save_log_button)
        log_layout.addLayout(log_header)
        self.tabs = QTabWidget()
        self.trace = QPlainTextEdit()
        self.trace.setReadOnly(True)
        self.trace.setPlaceholderText("生成后在此显示数据编码、纠错码、掩码和每一步矩阵。")
        self.trace.setAccessibleName("编码日志")
        self.matrix_view = QPlainTextEdit()
        self.matrix_view.setReadOnly(True)
        self.matrix_view.setPlaceholderText("生成后显示 21 × 21 数字矩阵；0 为白色，1 为黑色。")
        self.matrix_view.setAccessibleName("二维码数字矩阵")
        font = QFontDatabase.systemFont(QFontDatabase.FixedFont)
        font.setPointSize(10)
        for text_view in (self.trace, self.matrix_view):
            text_view.setFont(font)
            text_view.setLineWrapMode(QPlainTextEdit.NoWrap)
        self.tabs.addTab(self.trace, "编码日志")
        self.tabs.addTab(self.matrix_view, "数字矩阵")
        log_layout.addWidget(self.tabs)
        output_splitter.addWidget(log_panel)
        output_splitter.setSizes([430, 245])
        body.addWidget(output_splitter, 1)
        root.addLayout(body, 1)
        self.status = label("就绪 · 输入文字或载入一个样例。", "status", True)
        self.status.setMinimumHeight(32)
        root.addWidget(self.status)
        self._create_actions()
        self.controller = WorkbenchController(self)

    def _create_actions(self):
        file_menu = self.menuBar().addMenu("文件")
        self.generate_action = QAction("生成二维码", self)
        self.generate_action.setShortcut(QKeySequence("Ctrl+Return"))
        self.generate_action.triggered.connect(self.generate_button.click)
        file_menu.addAction(self.generate_action)
        self.save_action = QAction("保存 PNG", self)
        self.save_action.setShortcut(QKeySequence.Save)
        self.save_action.setEnabled(False)
        self.save_action.triggered.connect(self.save_image_button.click)
        file_menu.addAction(self.save_action)
        file_menu.addSeparator()
        close_action = QAction("关闭窗口", self)
        close_action.setShortcut(QKeySequence.Close)
        close_action.triggered.connect(self.close)
        file_menu.addAction(close_action)
        help_menu = self.menuBar().addMenu("帮助")
        info_action = QAction("Information · 使用说明", self)
        info_action.triggered.connect(self.information_button.click)
        help_menu.addAction(info_action)

    def input_text(self) -> str:
        # QTextDocument.toPlainText normalises non-breaking spaces. Preserve
        # ISO-8859-1 bytes using raw text and convert Qt paragraph boundaries.
        return self.text_input.document().toRawText().replace("\u2029", "\n")

    def set_status(self, text: str, error: bool = False):
        self.status.setText(text)
        self.status.setProperty("error", error)
        self.status.style().unpolish(self.status)
        self.status.style().polish(self.status)
