"""Read-only comparison of all mask candidates; lower total is better."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QAbstractItemView, QDialog, QHBoxLayout, QHeaderView, QLabel, QPushButton, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget

DESCRIPTIONS = ["掩码编号", "同色连续至少 5 格：3 分，之后每格 +1",
                "每个同色 2 × 2 方块 +3，重叠也计入", "类似定位图案的 1:1:3:1:1 比例及周围浅色区域，每方向 +40",
                "深色比例偏离 45%–55% 区间，每再偏离 5 个百分点 +10", "四项罚分之和，越低越好", "实际采用和最低罚分标记"]


class MaskScoresWidget(QWidget):
    def __init__(self, parent=None, allow_expand=True):
        super().__init__(parent)
        self.expanded_dialog = None
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 6, 0, 0)
        self.summary = QLabel()
        self.summary.setTextFormat(Qt.PlainText)
        self.summary.setWordWrap(True)
        header = QHBoxLayout()
        header.addWidget(self.summary, 1)
        self.expand_button = QPushButton("展开评分")
        self.expand_button.setVisible(allow_expand)
        self.expand_button.clicked.connect(self.expand)
        header.addWidget(self.expand_button)
        layout.addLayout(header)
        self.table = QTableWidget(0, 7)
        self.table.setHorizontalHeaderLabels(["掩码", "N1 连续", "N2 方块", "N3 定位", "N4 比例", "总分", "选择"])
        self.table.setAccessibleName("八种掩码四项罚分对比")
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.verticalHeader().hide()
        for index, description in enumerate(DESCRIPTIONS):
            self.table.horizontalHeaderItem(index).setToolTip(description)
        layout.addWidget(self.table)
        self.clear()

    def clear(self):
        if self.expanded_dialog is not None:
            self.expanded_dialog.close()
        self._result = None
        self.expand_button.setEnabled(False)
        self.summary.setText("生成后显示全部 8 种掩码的罚分；总分越低越好。悬停表头查看规则。")
        self.table.setRowCount(0)

    def set_result(self, result, automatic: bool):
        self._result, self._automatic = result, automatic
        self.expand_button.setEnabled(True)
        selected = result.mask_scores[result.mask]
        best = result.mask_scores[result.best_mask]
        self.summary.setText(f"{'自动' if automatic else '手动'}采用掩码 {result.mask}（{selected.total} 分）；最低罚分：掩码 {best.mask}（{best.total} 分）。同分取较小编号。")
        self.table.setRowCount(8)
        for row, score in enumerate(result.mask_scores):
            flags = []
            if score.mask == result.mask:
                flags.append("采用")
            if score.total == best.total:
                flags.append("最低")
            values = [score.mask, score.n1, score.n2, score.n3, score.n4, score.total, "/".join(flags)]
            for column, value in enumerate(values):
                item = QTableWidgetItem(str(value))
                item.setTextAlignment(Qt.AlignCenter)
                if score.mask == result.mask:
                    font = item.font()
                    font.setBold(True)
                    item.setFont(font)
                self.table.setItem(row, column, item)

    def expand(self):
        if self._result is None:
            return
        if self.expanded_dialog is not None:
            self.expanded_dialog.raise_()
            return
        dialog = QDialog(self)
        dialog.setWindowTitle("八种掩码 · 四项罚分对比")
        dialog.setAttribute(Qt.WA_DeleteOnClose)
        dialog.resize(900, 480)
        layout = QVBoxLayout(dialog)
        details = MaskScoresWidget(dialog, allow_expand=False)
        details.set_result(self._result, self._automatic)
        layout.addWidget(details)
        rule_text = QLabel("N1：同色连续；N2：同色方块；N3：类似定位图案；N4：深浅比例。\n评分包括格式位；仅数据和纠错模块参与掩码翻转。罚分较低不代表任何设备都能扫描。")
        rule_text.setWordWrap(True)
        layout.addWidget(rule_text)
        dialog.finished.connect(self.expanded_closed)
        self.expanded_dialog = dialog
        dialog.show()

    def expanded_closed(self):
        self.expanded_dialog = None
