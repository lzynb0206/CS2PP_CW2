"""Native workbench layout. User actions are connected in the controller."""

from PyQt5.QtCore import QPoint, Qt
from PyQt5.QtGui import QFontDatabase, QKeySequence
from PyQt5.QtWidgets import (
    QAction, QComboBox, QFrame, QGridLayout, QHBoxLayout, QLabel, QLayout, QMainWindow,
    QMenuBar, QPlainTextEdit, QPushButton, QScrollArea, QSizePolicy, QSplitter, QTabWidget,
    QToolTip, QVBoxLayout, QWidget,
)

from qr_app.core.encoder import DEMO_TEXTS
from qr_app.gui.controller import WorkbenchController
from qr_app.gui.preview import QRPreview
from qr_app.gui.masks import MaskScoresWidget
from qr_app.gui.process import EncodingProcessWidget
from qr_app.services.history import HistoryStore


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
    # Click/keyboard access as well as hover; show the tooltip.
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
        text_label = label('Input', "sectionTitle")
        input_heading.addWidget(text_label)
        input_heading.addStretch()
        self.clear_button = QPushButton('Clear')
        self.clear_button.setObjectName("inlineButton")
        self.clear_button.setToolTip('Clear input and results')
        self.clear_button.setAccessibleName('Clear input and results')
        input_heading.addWidget(self.clear_button)
        input_section.addLayout(input_heading)
        self.text_input = QPlainTextEdit()
        self.text_input.setObjectName("textInput")
        self.text_input.setPlaceholderText('Enter text or a short URL, e.g. known')
        self.text_input.setAccessibleName('Text to encode')
        self.text_input.setFixedHeight(96)
        text_label.setBuddy(self.text_input)
        input_section.addWidget(self.text_input)
        input_meta = QHBoxLayout()
        self.capacity = label('0 / 17 bytes', "muted", True)
        input_meta.addWidget(self.capacity, 1)
        character_help = 'Uses ISO-8859-1; Chinese and Greek characters are unsupported. Spaces are preserved.'
        self.text_input.setAccessibleDescription(character_help)
        self.charset_help = help_button("ISO-8859-1", 'Character set help', character_help)
        input_meta.addWidget(self.charset_help)
        input_section.addLayout(input_meta)
        inputs.addLayout(input_section)
        sidebar_divider(inputs)

        parameters = QVBoxLayout()
        parameters.setSpacing(12)
        settings_heading = QHBoxLayout()
        settings_heading.addWidget(label('QR settings', "sectionTitle"))
        settings_heading.addStretch()
        self.spec_help = help_button("?", 'QR settings help')
        settings_heading.addWidget(self.spec_help)
        parameters.addLayout(settings_heading)
        self.version_selector = QComboBox()
        self.version_selector.setAccessibleName('QR version')
        self.version_selector.addItem('Auto (smallest size)', None)
        self.version_selector.addItem("Version 1 · 21 × 21", 1)
        self.version_selector.addItem("Version 2 · 25 × 25", 2)
        self.version_selector.setCurrentIndex(self.version_selector.findData(version))
        self.ecc_selector = QComboBox()
        self.ecc_selector.setAccessibleName('QR error correction level')
        self.ecc_selector.addItem('Auto (lowest level)', None)
        for level in "LMQH":
            self.ecc_selector.addItem(level, level)
        self.ecc_selector.setCurrentIndex(self.ecc_selector.findData(ecc_level))
        self.mask_selector = QComboBox()
        self.mask_selector.setAccessibleName('Automatic or manual mask selection')
        self.mask_selector.addItem('Auto (lowest penalty)', None)
        for number in range(8):
            self.mask_selector.addItem(f'Manual · mask {number}', number)
        self.mask_selector.setCurrentIndex(self.mask_selector.findData(mask))
        settings_grid = QGridLayout()
        settings_grid.setHorizontalSpacing(14)
        settings_grid.setVerticalSpacing(12)
        settings_grid.setColumnStretch(1, 1)
        for row, (title, selector) in enumerate((('Version', self.version_selector),
                                               ('ECC', self.ecc_selector),
                                               ('Mask', self.mask_selector))):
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
        self.generate_button = QPushButton('Generate QR code')
        self.generate_button.setObjectName("primary")
        self.generate_button.setMinimumHeight(44)
        inputs.addWidget(self.generate_button)
        sidebar_divider(inputs)

        samples_section = QVBoxLayout()
        samples_section.setSpacing(12)
        samples_section.addWidget(label('Coursework samples', "sectionTitle"))
        sample_row = QHBoxLayout()
        sample_row.setSpacing(10)
        self.samples = QComboBox()
        self.samples.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.samples.setMinimumContentsLength(8)
        self.samples.setAccessibleName('Required coursework samples')
        for index, sample in enumerate(DEMO_TEXTS, start=1):
            self.samples.addItem(f"{index:02}  {sample}", sample)
            self.samples.setItemData(index - 1, sample, Qt.ToolTipRole)
        sample_row.addWidget(self.samples, 1)
        self.load_sample_button = QPushButton('Load')
        self.load_sample_button.setAccessibleName('Load sample and generate QR code')
        self.load_sample_button.setToolTip('Load sample and generate QR code')
        self.load_sample_button.setObjectName("sampleLoad")
        sample_row.addWidget(self.load_sample_button)
        samples_section.addLayout(sample_row)
        inputs.addLayout(samples_section)
        sidebar_divider(inputs)
        self.decode_button = QPushButton('Decode image…')
        inputs.addWidget(self.decode_button)
        inputs.addSpacing(10)
        self.information_button = QPushButton('Information · help')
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
        preview_header.addWidget(label('QR preview', "sectionTitle"))
        preview_header.addStretch()
        self.result_badge = label('Waiting for input', "resultBadge", True)
        preview_header.addWidget(self.result_badge)
        preview_layout.addLayout(preview_header)
        preview_tools = QHBoxLayout()
        preview_tools.setSpacing(10)
        self.appearance_button = QPushButton('Appearance')
        preview_tools.addWidget(self.appearance_button)
        self.history_button = QPushButton('History and stats')
        preview_tools.addWidget(self.history_button)
        preview_layout.addLayout(preview_tools)
        self.preview = QRPreview()
        # A full-height column keeps the QR large without reducing the details area.
        self.preview.setMinimumHeight(220)
        self.preview.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        preview_layout.addWidget(self.preview, 1)
        footer = QHBoxLayout()
        footer.setSpacing(10)
        self.specification = label('Not generated', "spec")
        self.specification.setAccessibleName('QR version, error correction level and mask')
        footer.addWidget(self.specification, 1, Qt.AlignVCenter)
        self.large_preview_button = QPushButton('Enlarge')
        self.large_preview_button.setToolTip('Enlarge preview')
        self.large_preview_button.setAccessibleName('Enlarge preview')
        self.large_preview_button.setObjectName("quiet")
        self.large_preview_button.setEnabled(False)
        footer.addWidget(self.large_preview_button)
        self.save_image_button = QPushButton('Save PNG')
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
        self.status = label('Ready · enter text or load a sample.', "status", True)
        result_details.addWidget(self.status)
        preview_layout.addLayout(result_details)
        output_splitter.addWidget(preview_panel)

        log_panel, log_layout = panel()
        log_panel.setMinimumWidth(500)
        log_panel.setMinimumHeight(280)
        self.tabs = QTabWidget()
        self.tabs.setObjectName("detailsTabs")
        self.tabs.tabBar().setExpanding(False)
        details_title = label('Details', "sectionTitle")
        log_layout.addWidget(details_title)
        self.trace = QPlainTextEdit()
        self.trace.setReadOnly(True)
        self.trace.setPlaceholderText('After generation, view data encoding, error correction, masks and each matrix step here.')
        self.trace.setAccessibleName('Encoding log')
        self.matrix_view = QPlainTextEdit()
        self.matrix_view.setReadOnly(True)
        self.matrix_view.setPlaceholderText('After generation, view the 21 × 21 or 25 × 25 numeric matrix: 0 is white, 1 is black.')
        self.matrix_view.setAccessibleName('QR numeric matrix')
        font = QFontDatabase.systemFont(QFontDatabase.FixedFont)
        font.setPointSize(10)
        for text_view in (self.trace, self.matrix_view):
            text_view.setFont(font)
            text_view.setLineWrapMode(QPlainTextEdit.NoWrap)
        for text_view, title in ((self.trace, 'Log'), (self.matrix_view, 'Matrix')):
            page = QWidget()
            page_layout = QVBoxLayout(page)
            page_layout.setContentsMargins(0, 16, 0, 0)
            page_layout.addWidget(text_view)
            self.tabs.addTab(page, title)
        self.mask_scores = MaskScoresWidget()
        self.tabs.addTab(self.mask_scores, 'Mask scores')
        self.process = EncodingProcessWidget()
        self.tabs.addTab(self.process, 'Process')
        self.tabs.setCurrentWidget(self.process)
        log_layout.addWidget(self.tabs)
        output_splitter.addWidget(log_panel)
        # Give the QR and encoding details independent full-height columns.
        output_splitter.setSizes([460, 590])
        body.addWidget(output_splitter, 1)
        root.addLayout(body, 1)
        self._create_actions()
        self.controller = WorkbenchController(self, history_store or HistoryStore())

    def _create_actions(self):
        self.setMenuBar(QMenuBar(self))
        file_menu = self.menuBar().addMenu('File')
        self.decode_action = QAction('Import QR image…', self)
        self.decode_action.setShortcut(QKeySequence.Open)
        self.decode_action.triggered.connect(self.decode_button.click)
        file_menu.addAction(self.decode_action)
        self.generate_action = QAction('Generate QR code', self)
        self.generate_action.setShortcut(QKeySequence("Ctrl+Return"))
        self.generate_action.triggered.connect(self.generate_button.click)
        file_menu.addAction(self.generate_action)
        self.save_action = QAction('Save PNG', self)
        self.save_action.setShortcut(QKeySequence.Save)
        self.save_action.setEnabled(False)
        self.save_action.triggered.connect(self.save_image_button.click)
        file_menu.addAction(self.save_action)
        history_action = QAction('History and stats', self)
        history_action.triggered.connect(self.history_button.click)
        file_menu.addAction(history_action)
        appearance_action = QAction('Appearance', self)
        appearance_action.triggered.connect(self.appearance_button.click)
        file_menu.addAction(appearance_action)
        file_menu.addSeparator()
        close_action = QAction('Close window', self)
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
