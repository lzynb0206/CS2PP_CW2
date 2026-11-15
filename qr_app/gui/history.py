"""Read-only history table and monochrome matplotlib charts in a Qt window."""

import json
from datetime import date

from PySide6.QtCore import QAbstractTableModel, QModelIndex, Qt
from PySide6.QtWidgets import (
    QAbstractItemView, QDialog, QHBoxLayout, QHeaderView, QLabel, QPlainTextEdit,
    QPushButton, QTableView, QTabWidget, QVBoxLayout, QWidget,
)
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from matplotlib.ticker import MaxNLocator

from qr_app.services.history import HistoryError, HistoryStore, summarize

DISPLAY_COLUMNS = ["timestamp", "success", "text", "version", "ecc_level", "mask",
                   "input_bytes", "id", "options", "error"]
HEADERS = ["生成时间", "结果", "输入原文", "版本", "纠错等级", "掩码",
           "输入字节", "唯一 ID", "选项", "失败原因"]


class HistoryTableModel(QAbstractTableModel):
    def __init__(self, frame, parent=None):
        super().__init__(parent)
        self.frame = frame.loc[:, DISPLAY_COLUMNS].iloc[::-1].reset_index(drop=True)

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self.frame)

    def columnCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(DISPLAY_COLUMNS)

    def data(self, index, role=Qt.DisplayRole):
        if not index.isValid() or role not in (Qt.DisplayRole, Qt.ToolTipRole):
            return None
        value = str(self.frame.iat[index.row(), index.column()])
        column = DISPLAY_COLUMNS[index.column()]
        if role == Qt.ToolTipRole:
            return value
        if column == "success":
            return "成功" if value == "true" else "失败"
        if column == "timestamp":
            return value[:19].replace("T", " ")
        if column == "text":
            return json.dumps(value, ensure_ascii=False)
        return value

    def headerData(self, section, orientation, role=Qt.DisplayRole):
        if role == Qt.DisplayRole:
            return HEADERS[section] if orientation == Qt.Horizontal else str(section + 1)
        return None


class HistoryDialog(QDialog):
    def __init__(self, store: HistoryStore, parent=None):
        super().__init__(parent)
        self.store = store
        self.setWindowTitle("生成历史与使用统计")
        self.resize(1080, 720)
        self.setMinimumSize(860, 620)
        self.figure = Figure(figsize=(10, 4), facecolor="white", layout="constrained")
        self.canvas = FigureCanvasQTAgg(self.figure)
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 20)
        root.setSpacing(14)
        header = QHBoxLayout()
        title = QLabel("历史与统计")
        title.setObjectName("appTitle")
        header.addWidget(title)
        header.addStretch()
        self.refresh_button = QPushButton("刷新记录")
        self.refresh_button.clicked.connect(self.refresh)
        header.addWidget(self.refresh_button)
        root.addLayout(header)
        self.summary_label = QLabel()
        self.summary_label.setObjectName("historySummary")
        root.addWidget(self.summary_label)
        self.message = QLabel()
        self.message.setTextFormat(Qt.PlainText)
        self.message.setWordWrap(True)
        self.message.setObjectName("muted")
        root.addWidget(self.message)
        self.tabs = QTabWidget()
        charts = QWidget()
        charts_layout = QVBoxLayout(charts)
        charts_layout.setContentsMargins(0, 12, 0, 0)
        charts_layout.addWidget(self.canvas, 1)
        caption = QLabel("左：各纠错等级次数（含失败）；Unresolved 为自动选择前失败、等级未确定的请求。右：每日成功与失败次数。")
        caption.setWordWrap(True)
        caption.setObjectName("muted")
        charts_layout.addWidget(caption)
        self.tabs.addTab(charts, "统计图")
        records = QWidget()
        records_layout = QVBoxLayout(records)
        records_layout.setContentsMargins(0, 12, 0, 0)
        self.table = QTableView()
        self.table.setAccessibleName("生成历史明细")
        self.table.setAlternatingRowColors(True)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.setWordWrap(False)
        self.table.verticalHeader().hide()
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Interactive)
        records_layout.addWidget(self.table, 1)
        self.details = QPlainTextEdit()
        self.details.setReadOnly(True)
        self.details.setMaximumHeight(130)
        self.details.setPlaceholderText("选择一条记录，查看完整输入、选项与失败原因。")
        records_layout.addWidget(self.details)
        self.tabs.addTab(records, "历史明细")
        root.addWidget(self.tabs, 1)
        location = QLabel(f"本地文件：{store.path}\n每次生成会自动保存输入原文；清除工作台输入不会删除历史。")
        location.setTextFormat(Qt.PlainText)
        location.setWordWrap(True)
        location.setTextInteractionFlags(Qt.TextSelectableByMouse)
        location.setObjectName("muted")
        root.addWidget(location)
        self.refresh()

    def refresh(self):
        self.details.clear()
        try:
            frame = self.store.read()
        except HistoryError as exc:
            self.summary_label.setText("历史暂不可用")
            self.message.setText(str(exc))
            previous = self.table.model()
            self.table.setModel(None)
            if previous is not None:
                previous.deleteLater()
            self.figure.clear()
            self.figure.text(0.5, 0.5, "History unavailable", ha="center", color="#666666")
            self.canvas.draw()
            return
        summary = summarize(frame)
        self.summary_label.setText(f"总请求  {summary.total}     /     成功  {summary.succeeded}     /     失败  {summary.failed}")
        self.message.setText("暂无记录。生成一次二维码后即可查看统计。" if frame.empty
                             else "统计包含全部已保存请求；历史明细按最新记录优先显示。支持 L/M/Q/H，未确定等级单列。")
        previous = self.table.model()
        model = HistoryTableModel(frame, self.table)
        self.table.setModel(model)
        if previous is not None:
            previous.deleteLater()
        self.table.selectionModel().currentRowChanged.connect(self.show_details)
        for index, width in enumerate([165, 65, 210, 55, 80, 55, 85, 220, 220, 260]):
            self.table.setColumnWidth(index, width)
        self._draw_charts(summary)

    def show_details(self, current, previous):
        if current.isValid():
            row = self.table.model().frame.iloc[current.row()]
            self.details.setPlainText("\n".join(f"{heading}：{row[column]}" for heading, column in zip(HEADERS, DISPLAY_COLUMNS)))

    def _draw_charts(self, summary):
        self.figure.clear()
        if summary.total == 0:
            self.figure.text(0.5, 0.5, "No history yet", ha="center", color="#777777", fontsize=14)
        else:
            ecc_axis, daily_axis = self.figure.subplots(1, 2)
            bars = ecc_axis.bar(summary.ecc_counts.index, summary.ecc_counts.values,
                                color=["#242424", "#737373", "#aaaaaa", "#d2d2d2"])
            ecc_axis.bar_label(bars, padding=4, fontsize=10)
            ecc_axis.set_ylim(0, max(1, int(summary.ecc_counts.max())) * 1.22)
            ecc_axis.set_title("ECC level frequency", loc="left", pad=18, fontsize=13)
            ecc_axis.set_xlabel("Requested ECC level")
            dates = summary.daily.index.tolist()
            positions = [date.fromisoformat(value).toordinal() for value in dates]
            daily_axis.plot(positions, summary.daily["true"], "o-", color="#222222", label="Success")
            daily_axis.plot(positions, summary.daily["false"], "s--", color="#888888", label="Failure")
            # Limit date labels without dropping any observations from the plot.
            step = max(1, (len(dates) + 5) // 6)
            tick_indices = sorted(set(list(range(0, len(dates), step)) + [len(dates) - 1]))
            daily_axis.set_xticks([positions[i] for i in tick_indices], [dates[i] for i in tick_indices], rotation=25, ha="right")
            daily_axis.set_ylim(bottom=0)
            daily_axis.set_title("Generation attempts by day", loc="left", pad=18, fontsize=13)
            daily_axis.legend(frameon=False)
            for axis in (ecc_axis, daily_axis):
                axis.set_ylabel("Requests")
                axis.yaxis.set_major_locator(MaxNLocator(integer=True))
                axis.set_axisbelow(True)
                axis.grid(axis="y", color="#eeeeee")
                axis.spines[["top", "right"]].set_visible(False)
                axis.spines[["left", "bottom"]].set_color("#dddddd")
                axis.tick_params(colors="#555555")
        self.canvas.draw()
