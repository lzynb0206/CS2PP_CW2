"""Accessible appearance editor with draft settings and a current-code preview.

Preview dimensions follow the selected QR version.
"""

from PyQt5.QtCore import Qt
from PyQt5.QtGui import QColor
from PyQt5.QtWidgets import (
    QCheckBox, QColorDialog, QComboBox, QDialog, QFormLayout, QFrame, QHBoxLayout, QLabel,
    QLineEdit, QPushButton, QScrollArea, QSizePolicy, QSpinBox, QVBoxLayout, QWidget,
)

from qr_app.core.appearance import Appearance, PRESETS, luminance
from qr_app.core.render import png_bytes
from qr_app.gui.preview import QRPreview


def message(text="", name="muted"):
    widget = QLabel(text)
    widget.setTextFormat(Qt.PlainText)
    widget.setWordWrap(True)
    widget.setObjectName(name)
    return widget


def card():
    frame = QFrame()
    frame.setObjectName("panel")
    layout = QVBoxLayout(frame)
    layout.setContentsMargins(20, 20, 20, 20)
    layout.setSpacing(16)
    return frame, layout


class AppearanceDialog(QDialog):
    def __init__(self, appearance: Appearance, large_text: bool, matrix=None, parent=None, *, symbol_size=21):
        super().__init__(parent)
        self.setWindowTitle('Appearance')
        self.setWindowModality(Qt.WindowModal)
        self.resize(1000, 620)
        self.setMinimumSize(940, 580)
        self.matrix = matrix
        self.symbol_size = matrix.shape[0] if matrix is not None else symbol_size
        self._loading = False
        root = QHBoxLayout(self)
        root.setContentsMargins(20, 20, 20, 20)
        root.setSpacing(16)
        settings_panel, settings_layout = card()
        settings_panel.setFixedWidth(440)
        header = QHBoxLayout()
        header.addWidget(message('Appearance settings', "sectionTitle"))
        header.addStretch()
        self.reset_button = QPushButton('Restore defaults')
        self.reset_button.setObjectName("inlineButton")
        self.reset_button.clicked.connect(self.reset_defaults)
        header.addWidget(self.reset_button)
        settings_layout.addLayout(header)
        controls = QWidget()
        form = QFormLayout(controls)
        form.setContentsMargins(0, 0, 0, 0)
        form.setRowWrapPolicy(QFormLayout.DontWrapRows)
        form.setFieldGrowthPolicy(QFormLayout.AllNonFixedFieldsGrow)
        form.setLabelAlignment(Qt.AlignVCenter)
        form.setSpacing(16)
        self.presets = QComboBox()
        self.presets.setAccessibleName('Appearance presets')
        for key, preset in PRESETS.items():
            self.presets.addItem(preset.name, key)
        self.presets.addItem('Custom', "custom")
        form.addRow('Preset', self.presets)
        self.foreground = QLineEdit()
        self.background = QLineEdit()
        self.foreground.setAccessibleName('Module colour hex value')
        self.background.setAccessibleName('Background colour hex value')
        for title, field in (('Module colour', self.foreground), ('Background colour', self.background)):
            field.setMaxLength(7)
            field.setMinimumWidth(100)
            field.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
            row = QWidget()
            layout = QHBoxLayout(row)
            layout.setContentsMargins(0, 0, 0, 0)
            layout.setSpacing(8)
            layout.addWidget(field, 1)
            button = QPushButton('Choose…')
            button.setAccessibleName(title + ' picker')
            button.clicked.connect(lambda checked=False, target=field: self.choose_color(target))
            layout.addWidget(button)
            field.textChanged.connect(self.edited)
            form.addRow(title, row)
        self.scale = QSpinBox()
        self.scale.setRange(4, 64)
        self.scale.setSingleStep(4)
        self.scale.setSuffix(' px / module')
        self.scale.setAccessibleName('Export pixels per module')
        form.addRow('Export size', self.scale)
        self.quiet_zone = QSpinBox()
        self.quiet_zone.setRange(4, 12)
        self.quiet_zone.setSuffix(' modules')
        self.quiet_zone.setAccessibleName('Quiet zone width')
        form.addRow('Quiet zone', self.quiet_zone)
        self.frame = QCheckBox('Outer frame')
        self.frame.setToolTip('Add a thin frame outside the quiet zone')
        self.frame.setAccessibleDescription('Add a thin frame outside the quiet zone')
        form.addRow(self.frame)
        self.large_text = QCheckBox('Large text')
        self.large_text.setToolTip('Large interface text (about 125%)')
        self.large_text.setAccessibleDescription('Large interface text (about 125%)')
        self.large_text.setChecked(large_text)
        form.addRow(self.large_text)
        scroll = QScrollArea()
        scroll.setObjectName("inputScroll")
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.NoFrame)
        scroll.setWidget(controls)
        controls.setAutoFillBackground(False)
        scroll.viewport().setAutoFillBackground(False)
        settings_layout.addWidget(scroll, 1)
        root.addWidget(settings_panel)
        preview_panel, right = card()
        right.addWidget(message('Preview', "sectionTitle"))
        self.preview = QRPreview()
        right.addWidget(self.preview, 1)
        self.metrics = message()
        right.addWidget(self.metrics)
        self.feedback = message("", "warning")
        right.addWidget(self.feedback)
        actions = QHBoxLayout()
        actions.setSpacing(10)
        actions.addStretch()
        self.cancel_button = QPushButton('Cancel')
        self.cancel_button.clicked.connect(self.reject)
        actions.addWidget(self.cancel_button)
        self.apply_button = QPushButton('Apply settings')
        self.apply_button.setObjectName("primary")
        self.apply_button.clicked.connect(self.accept)
        actions.addWidget(self.apply_button)
        right.addLayout(actions)
        root.addWidget(preview_panel, 1)
        self.presets.currentIndexChanged.connect(self.preset_changed)
        self.scale.valueChanged.connect(self.edited)
        self.quiet_zone.valueChanged.connect(self.edited)
        self.frame.toggled.connect(self.edited)
        self.load_style(appearance)

    def selected_style(self) -> Appearance:
        return Appearance(self.foreground.text().strip().lower(), self.background.text().strip().lower(),
                          self.scale.value(), self.quiet_zone.value(), self.frame.isChecked())

    def load_style(self, style: Appearance):
        self._loading = True
        self.foreground.setText(style.foreground)
        self.background.setText(style.background)
        self.scale.setValue(style.scale)
        self.quiet_zone.setValue(style.quiet_zone)
        self.frame.setChecked(style.frame)
        key = next((key for key, preset in PRESETS.items() if preset.appearance == style), "custom")
        self.presets.setCurrentIndex(self.presets.findData(key))
        self._loading = False
        self.update_feedback()

    def reset_defaults(self):
        self.large_text.setChecked(False)
        self.load_style(Appearance())

    def preset_changed(self):
        if not self._loading and self.presets.currentData() in PRESETS:
            self.load_style(PRESETS[self.presets.currentData()].appearance)

    def edited(self):
        if self._loading:
            return
        self._loading = True
        self.presets.setCurrentIndex(self.presets.findData("custom"))
        self._loading = False
        self.update_feedback()

    def choose_color(self, field):
        color = QColorDialog.getColor(QColor(field.text()), self, 'Choose an opaque colour',
                                      options=QColorDialog.DontUseNativeDialog)
        if color.isValid():
            field.setText(color.name())

    def update_feedback(self):
        preset = PRESETS.get(self.presets.currentData())
        description = preset.description if preset else 'Custom colours, size and frame. Settings use brightness differences rather than hue alone.'
        self.presets.setToolTip(description)
        self.presets.setAccessibleDescription(description)
        # Show each selected colour even when the pair fails the contrast check.
        for field in (self.foreground, self.background):
            color = field.text().strip()
            try:
                ink = "#000000" if luminance(color) > 0.179 else "#ffffff"
                field.setStyleSheet(f"QLineEdit {{ background: {color}; color: {ink}; }}")
            except ValueError:
                field.setStyleSheet("")
        try:
            style = self.selected_style()
            style.validate()
            warnings = style.warnings()
            pixels = style.pixels_for(self.symbol_size)
            self.metrics.setText(f'{pixels} × {pixels} px · contrast {style.contrast:.2f}:1')
            self.feedback.setText("\n".join(warnings))
            self.feedback.setVisible(bool(warnings))
            self.apply_button.setEnabled(True)
            self.preview.empty_text = 'Generate a QR code to preview'
            if self.matrix is not None:
                self.preview.set_png(png_bytes(self.matrix, appearance=style), style.modules_for(self.symbol_size))
        except ValueError as exc:
            self.apply_button.setEnabled(False)
            self.metrics.setText('These settings cannot be applied')
            self.feedback.setText(str(exc))
            self.feedback.setVisible(True)
            self.preview.empty_text = 'Preview unavailable'
            self.preview.set_png(None)

    def accept(self):
        try:
            self.selected_style().validate()
        except ValueError:
            self.update_feedback()
            return
        super().accept()


class LargePreviewDialog(QDialog):
    def __init__(self, outcome, parent=None):
        super().__init__(parent)
        self.setWindowTitle('Enlarged preview · keep the complete border when scanning')
        self.resize(720, 760)
        layout = QVBoxLayout(self)
        layout.addWidget(message('Drag the window edges to enlarge further. Increase screen brightness in low light.'))
        self.preview = QRPreview()
        self.preview.setMinimumSize(400, 400)
        self.preview.set_png(outcome.png, outcome.modules)
        layout.addWidget(self.preview, 1)
