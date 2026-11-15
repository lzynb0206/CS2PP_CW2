"""Accessible appearance editor with draft settings and a current-code preview.

V1/V2 dimension wiring: Codex-assisted version/ECC extension.
"""

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QCheckBox, QColorDialog, QComboBox, QDialog, QFormLayout, QHBoxLayout,
    QLabel, QLineEdit, QPushButton, QScrollArea, QSpinBox, QVBoxLayout, QWidget,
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


class AppearanceDialog(QDialog):
    def __init__(self, appearance: Appearance, large_text: bool, matrix=None, parent=None, *, symbol_size=21):
        super().__init__(parent)
        self.setWindowTitle("外观与无障碍")
        self.setWindowModality(Qt.WindowModal)
        self.resize(920, 680)
        self.setMinimumSize(820, 580)
        self.matrix = matrix
        self.symbol_size = matrix.shape[0] if matrix is not None else symbol_size
        self._loading = False
        root = QVBoxLayout(self)
        root.setContentsMargins(22, 18, 22, 18)
        root.addWidget(message("外观与无障碍", "appTitle"))
        body = QHBoxLayout()
        controls = QWidget()
        form = QFormLayout(controls)
        form.setRowWrapPolicy(QFormLayout.WrapLongRows)
        form.setSpacing(12)
        self.presets = QComboBox()
        self.presets.setAccessibleName("外观预设")
        for key, preset in PRESETS.items():
            self.presets.addItem(preset.name, key)
        self.presets.addItem("自定义", "custom")
        form.addRow("预设", self.presets)
        self.description = message()
        form.addRow(self.description)
        self.foreground = QLineEdit()
        self.background = QLineEdit()
        self.foreground.setAccessibleName("模块颜色十六进制值")
        self.background.setAccessibleName("背景颜色十六进制值")
        for title, field in (("模块颜色", self.foreground), ("背景颜色", self.background)):
            field.setMaxLength(7)
            row = QWidget()
            layout = QHBoxLayout(row)
            layout.setContentsMargins(0, 0, 0, 0)
            layout.addWidget(field)
            button = QPushButton("选择颜色")
            button.setAccessibleName(title + "选择器")
            button.clicked.connect(lambda checked=False, target=field: self.choose_color(target))
            layout.addWidget(button)
            field.textChanged.connect(self.edited)
            form.addRow(title, row)
        self.scale = QSpinBox()
        self.scale.setRange(4, 64)
        self.scale.setSingleStep(4)
        self.scale.setSuffix(" 像素 / 模块")
        self.scale.setAccessibleName("导出每模块像素数")
        form.addRow("导出尺寸", self.scale)
        self.quiet_zone = QSpinBox()
        self.quiet_zone.setRange(4, 12)
        self.quiet_zone.setSuffix(" 模块")
        self.quiet_zone.setAccessibleName("空白边界宽度")
        form.addRow("四周留白", self.quiet_zone)
        self.frame = QCheckBox("在留白之外添加细边框")
        form.addRow(self.frame)
        self.large_text = QCheckBox("界面大字模式（约 125%）")
        self.large_text.setChecked(large_text)
        form.addRow(self.large_text)
        form.addRow(message("始终使用完整方形模块和不透明背景；不覆盖定位图案或数据。更大的导出文件不会自动放大主窗口预览，可使用「放大预览」。"))
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.NoFrame)
        scroll.setWidget(controls)
        body.addWidget(scroll, 1)
        right = QVBoxLayout()
        right.addWidget(message("当前二维码 · 外观预览", "sectionTitle"))
        self.preview = QRPreview()
        right.addWidget(self.preview, 1)
        self.metrics = message()
        right.addWidget(self.metrics)
        self.feedback = message("", "warning")
        right.addWidget(self.feedback)
        right.addWidget(message("预览随窗口缩放。对比度指标是本程序的可读性提示，不是扫码认证；请用目标设备试扫，低亮度或旧设备优先选择黑白、大尺寸。"))
        body.addLayout(right, 1)
        root.addLayout(body, 1)
        actions = QHBoxLayout()
        self.reset_button = QPushButton("恢复默认")
        self.reset_button.clicked.connect(self.reset_defaults)
        actions.addWidget(self.reset_button)
        actions.addStretch()
        self.cancel_button = QPushButton("取消")
        self.cancel_button.clicked.connect(self.reject)
        actions.addWidget(self.cancel_button)
        self.apply_button = QPushButton("应用设置")
        self.apply_button.setObjectName("primary")
        self.apply_button.clicked.connect(self.accept)
        actions.addWidget(self.apply_button)
        root.addLayout(actions)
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
        color = QColorDialog.getColor(QColor(field.text()), self, "选择不透明颜色")
        if color.isValid():
            field.setText(color.name())

    def update_feedback(self):
        preset = PRESETS.get(self.presets.currentData())
        self.description.setText(preset.description if preset else "自定义颜色、尺寸和边框。设置以明暗差异为依据，不只依赖色相区别。")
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
            self.metrics.setText(f"导出 {pixels} × {pixels} px · 对比度 {style.contrast:.2f}:1\n留白 {style.quiet_zone} 模块 · 方形模块")
            self.feedback.setText("提示：" + "\n".join(warnings) if warnings else "通过本程序的外观检查。请保留完整留白，避免缩印、模糊滤镜和低屏幕亮度。")
            self.apply_button.setEnabled(True)
            self.preview.empty_text = "先在工作台生成二维码\n再查看当前二维码的外观"
            if self.matrix is not None:
                self.preview.set_png(png_bytes(self.matrix, appearance=style), style.modules_for(self.symbol_size))
        except ValueError as exc:
            self.apply_button.setEnabled(False)
            self.metrics.setText("当前设置无法应用")
            self.feedback.setText(str(exc))
            self.preview.empty_text = "当前设置无法预览\n请调整设置或恢复默认"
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
        self.setWindowTitle("放大预览 · 扫描时保留完整边界")
        self.resize(720, 760)
        layout = QVBoxLayout(self)
        layout.addWidget(message("拖动窗口边缘可继续放大；低亮度下建议提高屏幕亮度。"))
        self.preview = QRPreview()
        self.preview.setMinimumSize(400, 400)
        self.preview.set_png(outcome.png, outcome.modules)
        layout.addWidget(self.preview, 1)
