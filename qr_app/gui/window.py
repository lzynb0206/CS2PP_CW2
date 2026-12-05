"""Native workbench layout. User actions are connected in the controller."""

from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QFontDatabase, QKeySequence
from PySide6.QtWidgets import QFrame, QGridLayout, QHBoxLayout, QLayout, QToolTip, QScrollArea, QSizePolicy, QSplitter, QVBoxLayout

from qr_app.core.encoder import DEMO_TEXTS
from qr_app.gui.controller import WorkbenchController
from qr_app.gui.preview import QRPreview
from qr_app.gui.masks import MaskScoresWidget
from qr_app.services.history import HistoryStore
from qr_app.gui.localization import (
    QAction, QComboBox, QLabel, QMainWindow, QPlainTextEdit,
    QPushButton, QTabWidget, QWidget, QMenuBar, language,
)
from qr_app.i18n import message as tr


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


def sidebar_divider(layout):
    layout.addSpacing(18)
    line = QFrame()
    line.setObjectName("sectionDivider")
    line.setFixedHeight(1)
    layout.addWidget(line)
    layout.addSpacing(18)


def help_button(text, accessible_name, explanation=""):
    button = QPushButton(text)
    button.setObjectName("hintButton")
    button.setAccessibleName(accessible_name)
    button.setToolTip(explanation)
    button.setAccessibleDescription(explanation)
    # Click/keyboard access as well as hover; use the current translated tooltip.
    button.clicked.connect(lambda: QToolTip.showText(
        button.mapToGlobal(QPoint(0, button.height())), button.toolTip(), button))
    return button


class MainWindow(QMainWindow):
    def __init__(self, history_store: HistoryStore | None = None, mask: int | None = None,
                 version: int | None = None, ecc_level: str | None = None):
        super().__init__()
        # A space keeps the native title bar blank without an app-name fallback.
        self.setWindowTitle(" ")
        self.resize(1440, 780)
        self.setMinimumSize(1320, 720)
        self.setObjectName("mainWindow")
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(24, 22, 24, 16)
        root.setSpacing(16)
        body = QHBoxLayout()
        body.setSpacing(16)
        input_panel, inputs = panel()
        input_panel.setObjectName("inputPanel")
        inputs.setSpacing(0)

        # Separate input, QR settings and secondary tools with consistent spacing.
        input_section = QVBoxLayout()
        input_section.setSpacing(10)
        input_heading = QHBoxLayout()
        text_label = label(tr('输入内容'), "sectionTitle")
        input_heading.addWidget(text_label)
        input_heading.addStretch()
        self.clear_button = QPushButton(tr('清空'))
        self.clear_button.setObjectName("inlineButton")
        self.clear_button.setToolTip(tr('清除输入与结果'))
        self.clear_button.setAccessibleName(tr('清除输入与结果'))
        input_heading.addWidget(self.clear_button)
        input_section.addLayout(input_heading)
        self.text_input = QPlainTextEdit()
        self.text_input.setObjectName("textInput")
        self.text_input.setPlaceholderText(tr('输入文字或短网址，例如 known'))
        self.text_input.setAccessibleName(tr('待编码文字'))
        self.text_input.setFixedHeight(96)
        text_label.setBuddy(self.text_input)
        input_section.addWidget(self.text_input)
        input_meta = QHBoxLayout()
        self.capacity = label(tr('0 / 17 字节'), "muted", True)
        input_meta.addWidget(self.capacity, 1)
        character_help = tr('使用 ISO-8859-1 字符集，不支持中文和希腊字母。输入中的空格会被保留。')
        self.text_input.setAccessibleDescription(character_help)
        self.charset_help = help_button("ISO-8859-1", tr('字符集说明'), character_help)
        input_meta.addWidget(self.charset_help)
        input_section.addLayout(input_meta)
        inputs.addLayout(input_section)
        sidebar_divider(inputs)

        parameters = QVBoxLayout()
        parameters.setSpacing(12)
        settings_heading = QHBoxLayout()
        settings_heading.addWidget(label(tr('二维码参数'), "sectionTitle"))
        settings_heading.addStretch()
        self.spec_help = help_button("?", tr('参数说明'))
        settings_heading.addWidget(self.spec_help)
        parameters.addLayout(settings_heading)
        self.version_selector = QComboBox()
        self.version_selector.setAccessibleName(tr('二维码版本'))
        self.version_selector.addItem(tr('自动（最小可用尺寸）'), None)
        self.version_selector.addItem("Version 1 · 21 × 21", 1)
        self.version_selector.addItem("Version 2 · 25 × 25", 2)
        self.version_selector.setCurrentIndex(self.version_selector.findData(version))
        self.ecc_selector = QComboBox()
        self.ecc_selector.setAccessibleName(tr('二维码纠错等级'))
        self.ecc_selector.addItem(tr('自动（最低可用等级）'), None)
        for level in "LMQH":
            self.ecc_selector.addItem(level, level)
        self.ecc_selector.setCurrentIndex(self.ecc_selector.findData(ecc_level))
        self.mask_selector = QComboBox()
        self.mask_selector.setAccessibleName(tr('自动或手动选择掩码'))
        self.mask_selector.addItem(tr('自动选择（最低罚分）'), None)
        for number in range(8):
            self.mask_selector.addItem(tr('手动 · 掩码 {p0}', p0=number), number)
        self.mask_selector.setCurrentIndex(self.mask_selector.findData(mask))
        settings_grid = QGridLayout()
        settings_grid.setHorizontalSpacing(14)
        settings_grid.setVerticalSpacing(12)
        settings_grid.setColumnStretch(1, 1)
        for row, (title, selector) in enumerate(((tr('版本'), self.version_selector),
                                               (tr('纠错'), self.ecc_selector),
                                               (tr('掩码'), self.mask_selector))):
            caption = label(title, "fieldLabel")
            caption.setBuddy(selector)
            selector.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
            settings_grid.addWidget(caption, row, 0)
            settings_grid.addWidget(selector, row, 1)
        parameters.addLayout(settings_grid)
        self.spec_notice = label("", "muted", True)
        parameters.addWidget(self.spec_notice)
        inputs.addLayout(parameters)
        inputs.addSpacing(18)
        self.generate_button = QPushButton(tr('生成二维码'))
        self.generate_button.setObjectName("primary")
        self.generate_button.setMinimumHeight(44)
        inputs.addWidget(self.generate_button)
        sidebar_divider(inputs)

        samples_section = QVBoxLayout()
        samples_section.setSpacing(12)
        samples_section.addWidget(label(tr('作业样例'), "sectionTitle"))
        sample_row = QHBoxLayout()
        sample_row.setSpacing(10)
        self.samples = QComboBox()
        self.samples.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.samples.setMinimumContentsLength(8)
        self.samples.setAccessibleName(tr('作业指定样例'))
        for index, sample in enumerate(DEMO_TEXTS, start=1):
            self.samples.addItem(f"{index:02}  {sample}", sample)
            self.samples.setItemData(index - 1, sample, Qt.ToolTipRole)
        sample_row.addWidget(self.samples, 1)
        self.load_sample_button = QPushButton(tr('载入'))
        self.load_sample_button.setAccessibleName(tr('载入样例并生成二维码'))
        self.load_sample_button.setToolTip(tr('载入样例并生成二维码'))
        self.load_sample_button.setObjectName("sampleLoad")
        sample_row.addWidget(self.load_sample_button)
        samples_section.addLayout(sample_row)
        inputs.addLayout(samples_section)
        sidebar_divider(inputs)
        self.decode_button = QPushButton(tr('图片解码…'))
        inputs.addWidget(self.decode_button)
        inputs.addSpacing(10)
        self.information_button = QPushButton(tr('Information · 使用说明'))
        self.information_button.setObjectName("quiet")
        inputs.addWidget(self.information_button)
        inputs.addStretch()
        input_scroll = QScrollArea()
        input_scroll.setObjectName("inputScroll")
        input_scroll.setWidgetResizable(True)
        input_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        input_scroll.setFixedWidth(340)
        input_scroll.setFrameShape(QFrame.NoFrame)
        input_scroll.setWidget(input_panel)
        body.addWidget(input_scroll)

        output_splitter = QSplitter(Qt.Horizontal)
        output_splitter.setChildrenCollapsible(False)
        output_splitter.setHandleWidth(16)
        preview_panel, preview_layout = panel()
        preview_panel.setMinimumWidth(400)
        preview_layout.setSizeConstraint(QLayout.SetMinimumSize)
        preview_header = QHBoxLayout()
        preview_header.setSpacing(10)
        preview_header.addWidget(label(tr('二维码预览'), "sectionTitle"))
        preview_header.addStretch()
        self.result_badge = label(tr('等待输入'), "resultBadge", True)
        preview_header.addWidget(self.result_badge)
        preview_layout.addLayout(preview_header)
        preview_tools = QHBoxLayout()
        preview_tools.setSpacing(10)
        self.language_button = QPushButton("English")
        self.language_button.setAccessibleName(tr("切换界面语言"))
        self.language_button.clicked.connect(self.toggle_language)
        language.changed.connect(self.update_language_button)
        self.update_language_button()
        preview_tools.addWidget(self.language_button)
        self.appearance_button = QPushButton(tr('外观与无障碍'))
        preview_tools.addWidget(self.appearance_button)
        self.history_button = QPushButton(tr('历史与统计'))
        preview_tools.addWidget(self.history_button)
        preview_layout.addLayout(preview_tools)
        self.preview = QRPreview()
        # A full-height column keeps the QR large without reducing the details area.
        self.preview.setMinimumHeight(220)
        self.preview.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        preview_layout.addWidget(self.preview, 1)
        footer = QHBoxLayout()
        footer.setSpacing(10)
        self.specification = label(tr('待生成'), "spec")
        self.specification.setAccessibleName(tr('二维码版本、纠错等级与掩码'))
        footer.addWidget(self.specification, 1, Qt.AlignVCenter)
        self.large_preview_button = QPushButton(tr('放大'))
        self.large_preview_button.setToolTip(tr('放大预览'))
        self.large_preview_button.setAccessibleName(tr('放大预览'))
        self.large_preview_button.setObjectName("quiet")
        self.large_preview_button.setEnabled(False)
        footer.addWidget(self.large_preview_button)
        self.save_image_button = QPushButton(tr('保存 PNG'))
        self.save_image_button.setEnabled(False)
        footer.addWidget(self.save_image_button)
        preview_layout.addLayout(footer)
        self.appearance_summary = label("", "muted", True)
        self.export_summary = label("", "muted", True)
        self.quiet_summary = label("", "muted", True)
        self.contrast_summary = label("", "muted", True)
        appearance_details = QGridLayout()
        appearance_details.setHorizontalSpacing(24)
        appearance_details.setVerticalSpacing(10)
        appearance_details.setColumnStretch(0, 1)
        appearance_details.setColumnStretch(1, 1)
        for index, detail in enumerate((self.appearance_summary, self.export_summary,
                                        self.quiet_summary, self.contrast_summary)):
            appearance_details.addWidget(detail, index // 2, index % 2, Qt.AlignTop)
        result_details = QVBoxLayout()
        result_details.setSpacing(14)
        result_details.addLayout(appearance_details)
        self.status = label(tr('就绪 · 输入文字或载入一个样例。'), "status", True)
        result_details.addWidget(self.status)
        preview_layout.addLayout(result_details)
        output_splitter.addWidget(preview_panel)

        log_panel, log_layout = panel()
        log_panel.setMinimumWidth(500)
        log_panel.setMinimumHeight(280)
        self.tabs = QTabWidget()
        self.tabs.setObjectName("detailsTabs")
        self.tabs.tabBar().setExpanding(False)
        title_corner = QWidget()
        title_layout = QHBoxLayout(title_corner)
        title_layout.setContentsMargins(0, 0, 24, 0)
        details_title = label(tr('编码详情'), "sectionTitle")
        details_title.setMinimumHeight(38)
        title_layout.addWidget(details_title)
        self.tabs.setCornerWidget(title_corner, Qt.TopLeftCorner)
        self.trace = QPlainTextEdit()
        self.trace.setReadOnly(True)
        self.trace.setPlaceholderText(tr('生成后在此显示数据编码、纠错码、掩码和每一步矩阵。'))
        self.trace.setAccessibleName(tr('编码日志'))
        self.matrix_view = QPlainTextEdit()
        self.matrix_view.setReadOnly(True)
        self.matrix_view.setPlaceholderText(tr('生成后显示 21 × 21 或 25 × 25 数字矩阵；0 为白色，1 为黑色。'))
        self.matrix_view.setAccessibleName(tr('二维码数字矩阵'))
        font = QFontDatabase.systemFont(QFontDatabase.FixedFont)
        font.setPointSize(10)
        for text_view in (self.trace, self.matrix_view):
            text_view.setFont(font)
            text_view.setLineWrapMode(QPlainTextEdit.NoWrap)
        for text_view, title in ((self.trace, tr('日志')), (self.matrix_view, tr('矩阵'))):
            page = QWidget()
            page_layout = QVBoxLayout(page)
            page_layout.setContentsMargins(0, 16, 0, 0)
            page_layout.addWidget(text_view)
            self.tabs.addTab(page, title)
        self.mask_scores = MaskScoresWidget()
        self.tabs.addTab(self.mask_scores, tr('掩码评分'))
        log_layout.addWidget(self.tabs)
        output_splitter.addWidget(log_panel)
        # Give the QR and encoding details independent full-height columns.
        output_splitter.setSizes([460, 590])
        body.addWidget(output_splitter, 1)
        root.addLayout(body, 1)
        self._create_actions()
        self.controller = WorkbenchController(self, history_store or HistoryStore())

    def toggle_language(self):
        language.set("en" if language.code == "zh" else "zh")

    def update_language_button(self):
        self.language_button.setText("中文" if language.code == "en" else "English")

    def _create_actions(self):
        self.setMenuBar(QMenuBar(self))
        file_menu = self.menuBar().addMenu(tr('文件'))
        self.decode_action = QAction(tr('导入二维码图片…'), self)
        self.decode_action.setShortcut(QKeySequence.Open)
        self.decode_action.triggered.connect(self.decode_button.click)
        file_menu.addAction(self.decode_action)
        self.generate_action = QAction(tr('生成二维码'), self)
        self.generate_action.setShortcut(QKeySequence("Ctrl+Return"))
        self.generate_action.triggered.connect(self.generate_button.click)
        file_menu.addAction(self.generate_action)
        self.save_action = QAction(tr('保存 PNG'), self)
        self.save_action.setShortcut(QKeySequence.Save)
        self.save_action.setEnabled(False)
        self.save_action.triggered.connect(self.save_image_button.click)
        file_menu.addAction(self.save_action)
        history_action = QAction(tr('历史与统计'), self)
        history_action.triggered.connect(self.history_button.click)
        file_menu.addAction(history_action)
        appearance_action = QAction(tr('外观与无障碍'), self)
        appearance_action.triggered.connect(self.appearance_button.click)
        file_menu.addAction(appearance_action)
        file_menu.addSeparator()
        close_action = QAction(tr('关闭窗口'), self)
        close_action.setShortcut(QKeySequence.Close)
        close_action.triggered.connect(self.close)
        file_menu.addAction(close_action)

    def input_text(self) -> str:
        # QTextDocument.toPlainText normalises non-breaking spaces. Preserve
        # ISO-8859-1 bytes using raw text and convert Qt paragraph boundaries.
        return self.text_input.document().toRawText().replace("\u2029", "\n")

    def set_status(self, text: str, error: bool = False):
        self.status_message = text
        self.status.setText(text)
        self.status.setProperty("error", error)
        self.status.style().unpolish(self.status)
        self.status.style().polish(self.status)
