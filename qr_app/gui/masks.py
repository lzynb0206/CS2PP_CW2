"""Read-only comparison of all mask candidates; lower total is better."""

from PyQt5.QtCore import QEvent, Qt
from PyQt5.QtGui import QColor
from PyQt5.QtWidgets import (
    QAbstractItemView, QDialog, QHBoxLayout, QHeaderView, QLabel, QPushButton, QTableWidget,
    QTableWidgetItem, QVBoxLayout, QWidget,
)


DESCRIPTIONS = ['Mask number', 'Runs of at least 5 identical modules: 3 points, then +1 per extra module',
                '+3 for every uniform 2 × 2 square, including overlaps', 'Finder-like 1:1:3:1:1 patterns and surrounding light areas: +40 per direction',
                'Dark proportion outside 45%–55%: +10 per further 5 percentage points', 'Sum of all four penalties; lower is better', 'Selected and lowest-penalty markers']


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
        self.expand_button = QPushButton('Expand scores')
        self.expand_button.setVisible(allow_expand)
        self.expand_button.clicked.connect(self.expand)
        header.addWidget(self.expand_button)
        layout.addLayout(header)
        self.table = QTableWidget(0, 7)
        self.table.setObjectName("maskTable")
        self.table.setShowGrid(False)
        self.table.setAlternatingRowColors(True)
        self.headers = ['Mask', 'N1', 'N2', 'N3', 'N4', 'Total', 'Selection']
        self.set_headers()
        self.table.setAccessibleName('Four penalty scores for all eight masks')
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

    def update_table_spacing(self):
        self.table.verticalHeader().setMinimumSectionSize(max(32, self.table.fontMetrics().height() + 14))
        self.table.horizontalHeader().setMinimumSectionSize(max(64, self.table.fontMetrics().horizontalAdvance("0000") + 24))

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() in (QEvent.FontChange, QEvent.ApplicationFontChange, QEvent.StyleChange) and hasattr(self, "table"):
            self.update_table_spacing()

    def set_headers(self):
        self.table.setHorizontalHeaderLabels(self.headers)
        for index, description in enumerate(DESCRIPTIONS):
            self.table.horizontalHeaderItem(index).setToolTip(description)

    def clear(self):
        if self.expanded_dialog is not None:
            self.expanded_dialog.close()
        self._result = None
        self.expand_button.setEnabled(False)
        self.summary.setText('Generate a QR code to compare all 8 masks.')
        self.summary.setToolTip('Generate to compare all 8 masks. Lower totals are better; hover over headers for the rules.')
        self.table.setRowCount(0)

    def set_result(self, result, automatic: bool):
        self._result, self._automatic = result, automatic
        self.expand_button.setEnabled(True)
        selected = result.mask_scores[result.mask]
        best = result.mask_scores[result.best_mask]
        selection = 'Automatically selected' if automatic else 'Manually selected'
        self.summary.setText(f'{selection} mask {result.mask} · total {selected.total}')
        self.summary.setToolTip(
            f'{selection} mask {result.mask} ({selected.total} points); '
            f'lowest penalty: mask {best.mask} ({best.total} points). Ties use the lower mask number.'
        )
        self.table.setRowCount(8)
        for row, score in enumerate(result.mask_scores):
            flags = []
            if score.mask == result.mask:
                flags.append('Selected')
            if score.total == best.total:
                flags.append('Lowest')
            values = [score.mask, score.n1, score.n2, score.n3, score.n4, score.total, "/".join(flags)]
            for column, value in enumerate(values):
                item = QTableWidgetItem(str(value))
                item.setToolTip(str(value))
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
        dialog.setWindowTitle(" ")
        dialog.setAttribute(Qt.WA_DeleteOnClose)
        dialog.resize(900, 480)
        layout = QVBoxLayout(dialog)
        details = MaskScoresWidget(dialog, allow_expand=False)
        details.set_result(self._result, self._automatic)
        layout.addWidget(details)
        rule_text = QLabel('N1: uniform runs; N2: uniform squares; N3: finder-like patterns; N4: dark/light balance.')
        rule_text.setWordWrap(True)
        layout.addWidget(rule_text)
        dialog.finished.connect(self.expanded_closed)
        self.expanded_dialog = dialog
        dialog.show()

    def expanded_closed(self):
        self.expanded_dialog = None
