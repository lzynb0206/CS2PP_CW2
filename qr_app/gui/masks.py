"""Read-only comparison of all mask candidates; lower total is better."""

from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QAbstractItemView, QHBoxLayout, QHeaderView, QTableWidgetItem, QVBoxLayout

from qr_app.gui.localization import (
    QDialog, QLabel, QPushButton, QWidget, language,
    display, QTableWidget,
)
from qr_app.i18n import join_text, message as tr

DESCRIPTIONS = [tr('掩码编号'), tr('同色连续至少 5 格：3 分，之后每格 +1'),
                tr('每个同色 2 × 2 方块 +3，重叠也计入'), tr('类似定位图案的 1:1:3:1:1 比例及周围浅色区域，每方向 +40'),
                tr('深色比例偏离 45%–55% 区间，每再偏离 5 个百分点 +10'), tr('四项罚分之和，越低越好'), tr('实际采用和最低罚分标记')]


class MaskScoresWidget(QWidget):
    def __init__(self, parent=None, allow_expand=True):
        super().__init__(parent)
        self.expanded_dialog = None
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 16, 0, 0)
        layout.setSpacing(12)
        self.summary = QLabel()
        self.summary.setObjectName("maskSummary")
        self.summary.setTextFormat(Qt.PlainText)
        self.summary.setWordWrap(True)
        header = QHBoxLayout()
        header.setSpacing(16)
        header.addWidget(self.summary, 1)
        self.expand_button = QPushButton(tr('展开评分'))
        self.expand_button.setVisible(allow_expand)
        self.expand_button.clicked.connect(self.expand)
        header.addWidget(self.expand_button)
        layout.addLayout(header)
        self.table = QTableWidget(0, 7)
        self.table.setObjectName("maskTable")
        self.table.setShowGrid(False)
        self.table.setAlternatingRowColors(True)
        self.headers = [tr('掩码'), tr('N1 连续'), tr('N2 方块'), tr('N3 定位'), tr('N4 比例'), tr('总分'), tr('选择')]
        self.translate_headers()
        self.table.setAccessibleName(tr('八种掩码四项罚分对比'))
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(6, QHeaderView.ResizeToContents)
        self.table.verticalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.verticalHeader().hide()
        self.update_table_spacing()
        layout.addWidget(self.table, 1)
        self.clear()
        language.changed.connect(self.retranslate)

    def update_table_spacing(self):
        self.table.verticalHeader().setMinimumSectionSize(max(32, self.table.fontMetrics().height() + 14))
        self.table.horizontalHeader().setMinimumSectionSize(max(64, self.table.fontMetrics().horizontalAdvance("0000") + 24))

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() in (QEvent.FontChange, QEvent.ApplicationFontChange, QEvent.StyleChange) and hasattr(self, "table"):
            self.update_table_spacing()

    def translate_headers(self):
        self.table.setHorizontalHeaderLabels([display(value) for value in self.headers])
        for index, description in enumerate(DESCRIPTIONS):
            self.table.horizontalHeaderItem(index).setToolTip(display(description))

    def retranslate(self):
        self.translate_headers()
        if self._result is not None:
            self.set_result(self._result, self._automatic)

    def clear(self):
        if self.expanded_dialog is not None:
            self.expanded_dialog.close()
        self._result = None
        self.expand_button.setEnabled(False)
        self.summary.setText(tr('生成后显示 8 种掩码评分。'))
        self.summary.setToolTip(tr('生成后显示全部 8 种掩码的罚分；总分越低越好。悬停表头查看规则。'))
        self.table.setRowCount(0)

    def set_result(self, result, automatic: bool):
        self._result, self._automatic = result, automatic
        self.expand_button.setEnabled(True)
        selected = result.mask_scores[result.mask]
        best = result.mask_scores[result.best_mask]
        self.summary.setText(tr('{p0}采用掩码 {p1} · 总分 {p2}', p0=tr('自动') if automatic else tr('手动'), p1=result.mask, p2=selected.total))
        self.summary.setToolTip(tr('{p0}采用掩码 {p1}（{p2} 分）；最低罚分：掩码 {p3}（{p4} 分）。同分取较小编号。', p0=tr('自动') if automatic else tr('手动'), p1=result.mask, p2=selected.total, p3=best.mask, p4=best.total))
        self.table.setRowCount(8)
        for row, score in enumerate(result.mask_scores):
            flags = []
            if score.mask == result.mask:
                flags.append(tr('采用'))
            if score.total == best.total:
                flags.append(tr('最低'))
            values = [score.mask, score.n1, score.n2, score.n3, score.n4, score.total, join_text("/", flags)]
            for column, value in enumerate(values):
                item = QTableWidgetItem(display(value))
                item.setToolTip(display(value))
                item.setTextAlignment(Qt.AlignCenter)
                if score.mask == result.mask:
                    font = item.font()
                    font.setBold(True)
                    item.setFont(font)
                    item.setBackground(QColor("#eeeeee"))
                self.table.setItem(row, column, item)

    def expand(self):
        if self._result is None:
            return
        if self.expanded_dialog is not None:
            self.expanded_dialog.raise_()
            return
        dialog = QDialog(self)
        dialog.setWindowTitle(tr('八种掩码 · 四项罚分对比'))
        dialog.setAttribute(Qt.WA_DeleteOnClose)
        dialog.resize(900, 480)
        layout = QVBoxLayout(dialog)
        details = MaskScoresWidget(dialog, allow_expand=False)
        details.set_result(self._result, self._automatic)
        layout.addWidget(details)
        rule_text = QLabel(tr('N1：同色连续；N2：同色方块；N3：类似定位图案；N4：深浅比例。\n评分包括格式位；仅数据和纠错模块参与掩码翻转。罚分较低不代表任何设备都能扫描。'))
        rule_text.setWordWrap(True)
        layout.addWidget(rule_text)
        dialog.finished.connect(self.expanded_closed)
        self.expanded_dialog = dialog
        dialog.show()

    def expanded_closed(self):
        self.expanded_dialog = None
