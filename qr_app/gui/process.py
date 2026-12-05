"""Bilingual, monochrome walkthrough of the encoder's captured stage values.

Codex-assisted slideshow enhancement. Playback never re-encodes data or writes
history. PNG export paints a complete annotated slide, independent of viewport.
"""

from math import atan2, ceil, cos, sin
from pathlib import Path

from PySide6.QtCore import QBuffer, QEvent, QIODevice, QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QFont, QFontMetricsF, QImage, QPainter, QPen, QPolygonF
from PySide6.QtWidgets import QHBoxLayout, QScrollArea, QSizePolicy, QVBoxLayout

from qr_app.gui.localization import (
    QComboBox, QFileDialog, QLabel, QMessageBox, QPushButton, QWidget, display, language,
)
from qr_app.i18n import join_text, message as tr
from qr_app.services.files import write_bytes


class StepCanvas(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.step = None
        self.position = 0
        self.total = 0
        self.setMinimumHeight(460)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.setAccessibleName(tr('生成过程图示'))
        language.changed.connect(self.update)

    def set_step(self, step, position=0, total=0):
        self.step, self.position, self.total = step, position, total
        self.setAccessibleDescription(join_text('\n', (step.title, step.description)) if step else '')
        self._fit_height()
        self.update()

    def _fit_height(self):
        minimum = 460
        if self.step is not None:
            if self.step.kind == 'bits':
                minimum = max(minimum, ceil(len(self.step.values) / 16) * 22 + 220)
            elif self.step.kind == 'bytes':
                minimum = max(minimum, ceil(len(self.step.values) / 4) * 54 + 200)
        self.setMinimumHeight(minimum + (80 if self.font().pointSizeF() > 12 else 0))

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() in (QEvent.FontChange, QEvent.ApplicationFontChange):
            self._fit_height()

    def _text(self, painter, rect, text, *, size=None, color='#333333', bold=False, center=False):
        font = QFont(self.font())
        if size is not None:
            font.setPointSizeF(size)
        font.setBold(bold)
        painter.setFont(font)
        painter.setPen(QColor(color))
        flags = Qt.TextWordWrap | (Qt.AlignCenter if center else Qt.AlignLeft | Qt.AlignTop)
        painter.drawText(rect, flags, display(text))

    def _paragraph(self, painter, x, y, width, text, *, size=None, color='#333333', bold=False):
        font = QFont(self.font())
        if size is not None:
            font.setPointSizeF(size)
        font.setBold(bold)
        height = QFontMetricsF(font, painter.device()).boundingRect(
            QRectF(0, 0, width, 2000), Qt.TextWordWrap, display(text)).height()
        self._text(painter, QRectF(x, y, width, height + 4), text, size=size, color=color, bold=bold)
        return height + 4

    def _legend(self):
        step = self.step
        if step.kind == 'bytes':
            return tr('原文：{text}', text=repr(bytes(step.values).decode('iso-8859-1')))
        if step.kind == 'bits':
            return join_text('  ·  ', (tr('{label} {count} 位', label=label, count=count)
                                      for label, count in step.groups if count))
        if step.kind == 'codewords':
            return tr('浅色：数据码字  ·  深色：纠错码字')
        if step.kind == 'masks':
            score = step.scores[step.selected]
            return tr('当前罚分  N1 {n1}  ·  N2 {n2}  ·  N3 {n3}  ·  N4 {n4}',
                      n1=score.n1, n2=score.n2, n3=score.n3, n4=score.n4)
        return tr('最终结果') if step.key == 'final' else tr('灰色：待填位置  ·  过程示意')

    def paintEvent(self, event):
        painter = QPainter(self)
        self._paint(painter, QRectF(self.rect()))

    def _paint(self, painter, rect):
        painter.fillRect(rect, QColor('#ffffff'))
        if self.step is None:
            self._text(painter, rect.adjusted(24, 24, -24, -24),
                       tr('生成二维码后，逐步查看编码过程。'), color='#888888', center=True)
            return
        width = rect.width() - 24
        y = self._paragraph(painter, 12, 12, width,
                            f'{self.position + 1:02} / {self.total:02}', color='#888888') + 22
        y += self._paragraph(painter, 12, y, width, self.step.title,
                             size=self.font().pointSizeF() + 5, bold=True) + 10
        y += self._paragraph(painter, 12, y, width, self.step.description, color='#666666') + 18
        legend = self._legend()
        legend_height = QFontMetricsF(self.font(), painter.device()).boundingRect(
            QRectF(0, 0, width, 2000), Qt.TextWordWrap, display(legend)).height() + 8
        bottom = rect.height() - legend_height - 12
        area = QRectF(12, y, width, max(100, bottom - y - 20))
        if self.step.kind in ('bytes', 'bits', 'codewords'):
            self._draw_values(painter, area)
        elif self.step.kind == 'masks':
            self._draw_candidates(painter, area)
        else:
            self._draw_matrix(painter, area, self.step.matrix, self.step.pending,
                              self.step.highlighted, self.step.path)
        painter.setPen(QPen(QColor('#eeeeee'), 1))
        painter.drawLine(QPointF(12, bottom - 8), QPointF(rect.width() - 12, bottom - 8))
        self._text(painter, QRectF(12, bottom, width, legend_height), legend, color='#777777')

    def _draw_values(self, painter, area):
        step = self.step
        bits = step.kind == 'bits'
        columns = 16 if bits else (4 if step.kind == 'bytes' else 8)
        rows = ceil(len(step.values) / columns)
        gap = 2 if bits else 6
        cell_w = (area.width() - gap * (columns - 1)) / columns
        cell_h = min((area.height() - gap * (rows - 1)) / rows, 26 if bits else 76 if step.kind == 'bytes' else 42)
        top = area.y() + (area.height() - rows * cell_h - (rows - 1) * gap) / 2
        roles = [index for index, (_, count) in enumerate(step.groups) for _ in range(count)]
        shades = ('#242424', '#777777', '#eeeeee', '#bbbbbb', '#ffffff')
        for index, value in enumerate(step.values):
            row, col = divmod(index, columns)
            box = QRectF(area.x() + col * (cell_w + gap), top + row * (cell_h + gap), cell_w, cell_h)
            role = roles[index] if roles else 2
            if step.kind == 'codewords':
                role = 0 if role == 1 else 2
            painter.fillRect(box, QColor(shades[role]))
            painter.setPen(QPen(QColor('#dddddd'), 0.7))
            painter.drawRect(box)
            color = '#ffffff' if role in (0, 1) else '#333333'
            if step.kind == 'bytes':
                self._text(painter, box, f'{chr(value)!r}   {value:02X}\n{value:08b}',
                           size=min(self.font().pointSizeF(), 11), center=True)
            else:
                self._text(painter, box, str(value) if bits else f'{value:02X}',
                           size=min(self.font().pointSizeF(), 11), color=color, center=True)

    def _draw_matrix(self, painter, area, matrix, pending=None, highlighted=None, path=()):
        size = matrix.shape[0]
        scale = max(1, int(min(area.width(), area.height()) / (size + 8)))
        edge = (size + 8) * scale
        x = area.x() + (area.width() - edge) / 2 + 4 * scale
        y = area.y() + (area.height() - edge) / 2 + 4 * scale
        painter.setRenderHint(QPainter.Antialiasing, False)
        for row in range(size):
            for col in range(size):
                color = '#dddddd' if pending is not None and pending[row, col] else '#000000' if matrix[row, col] else '#ffffff'
                box = QRectF(x + col * scale, y + row * scale, scale, scale)
                painter.fillRect(box, QColor(color))
                if pending is not None and pending[row, col]:
                    painter.setPen(QPen(QColor('#ffffff'), 0.5))
                    painter.drawRect(box)
                if highlighted is not None and highlighted[row, col]:
                    painter.setPen(Qt.NoPen)
                    painter.setBrush(QColor('#aaaaaa' if matrix[row, col] else '#555555'))
                    radius = max(1, scale / 7)
                    painter.drawEllipse(box.center(), radius, radius)
        if path:
            painter.setRenderHint(QPainter.Antialiasing)
            points = [QPointF(x + (col + 0.5) * scale, y + (row + 0.5) * scale) for row, col in path]
            painter.setPen(QPen(QColor('#777777'), 1.8))
            painter.drawPolyline(QPolygonF(points))
            angle = atan2(points[-1].y() - points[-2].y(), points[-1].x() - points[-2].x())
            tip = points[-1]
            arrow = QPolygonF([tip, QPointF(tip.x() - 6 * cos(angle - 0.6), tip.y() - 6 * sin(angle - 0.6)),
                              QPointF(tip.x() - 6 * cos(angle + 0.6), tip.y() - 6 * sin(angle + 0.6))])
            painter.setBrush(QColor('#777777'))
            painter.drawPolygon(arrow)
        painter.setBrush(Qt.NoBrush)

    def _draw_candidates(self, painter, area):
        gap = 8
        width = (area.width() - 3 * gap) / 4
        height = min((area.height() - gap) / 2, width + 64)
        top = area.y() + (area.height() - 2 * height - gap) / 2
        for index, matrix in enumerate(self.step.candidates):
            row, col = divmod(index, 4)
            card = QRectF(area.x() + col * (width + gap), top + row * (height + gap), width, height)
            selected = index == self.step.selected
            painter.setPen(QPen(QColor('#333333' if selected else '#eeeeee'), 2 if selected else 1))
            painter.setBrush(Qt.NoBrush)
            painter.drawRoundedRect(card, 5, 5)
            self._text(painter, QRectF(card.x(), card.y() + 4, width, 20), f'MASK {index}', size=9, center=True)
            self._draw_matrix(painter, card.adjusted(4, 22, -4, -44), matrix)
            self._text(painter, QRectF(card.x(), card.bottom() - 42, width, 20),
                       str(self.step.scores[index].total), size=11, bold=selected, center=True)
            tag = tr('采用 / 最低') if selected and index == self.step.best else tr('采用') if selected else tr('最低') if index == self.step.best else ''
            self._text(painter, QRectF(card.x(), card.bottom() - 23, width, 18), tag, size=8, color='#777777', center=True)

    def png_bytes(self):
        if self.step is None:
            raise ValueError('No encoding step to export.')
        image = QImage(1200, 1500, QImage.Format_ARGB32)
        image.fill(QColor('#ffffff'))
        painter = QPainter(image)
        painter.scale(2, 2)
        self._paint(painter, QRectF(0, 0, 600, 750))
        painter.end()
        buffer = QBuffer()
        buffer.open(QIODevice.WriteOnly)
        if not image.save(buffer, 'PNG'):
            raise OSError('Unable to encode the slide as PNG.')
        return bytes(buffer.data())


class EncodingProcessWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.steps = ()
        self.index = 0
        self.timer = QTimer(self)
        self.timer.setInterval(2200)
        self.timer.timeout.connect(self._advance)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 16, 0, 0)
        layout.setSpacing(12)
        self.selector = QComboBox()
        self.selector.setAccessibleName(tr('选择编码步骤'))
        self.selector.currentIndexChanged.connect(self.select_step)
        layout.addWidget(self.selector)
        self.canvas = StepCanvas()
        scroll = QScrollArea()
        scroll.setObjectName('inputScroll')
        scroll.setFrameShape(QScrollArea.NoFrame)
        scroll.setWidgetResizable(True)
        scroll.setWidget(self.canvas)
        layout.addWidget(scroll, 1)
        navigation = QHBoxLayout()
        navigation.setSpacing(10)
        self.previous_button = QPushButton(tr('上一步'))
        self.play_button = QPushButton(tr('播放'))
        self.next_button = QPushButton(tr('下一步'))
        self.previous_button.clicked.connect(lambda: self.select_step(self.index - 1))
        self.play_button.clicked.connect(self.toggle_playback)
        self.next_button.clicked.connect(lambda: self.select_step(self.index + 1))
        for button in (self.previous_button, self.play_button, self.next_button):
            navigation.addWidget(button, 1)
        layout.addLayout(navigation)
        footer = QHBoxLayout()
        self.message = QLabel()
        self.message.setObjectName('muted')
        self.message.setTextFormat(Qt.PlainText)
        self.message.setWordWrap(True)
        footer.addWidget(self.message, 1)
        self.save_button = QPushButton(tr('保存步骤'))
        self.save_button.setToolTip(tr('保存带说明的当前步骤 PNG'))
        self.save_button.clicked.connect(self.save_step)
        footer.addWidget(self.save_button)
        layout.addLayout(footer)
        self.clear()

    def clear(self):
        self.pause()
        self.steps = ()
        self.index = 0
        self.selector.blockSignals(True)
        # Drop translated item bindings before removing the entries.
        for index in range(self.selector.count()):
            self.selector.setItemText(index, '')
        self.selector.clear()
        self.selector.blockSignals(False)
        self.canvas.set_step(None)
        self.message.clear()
        self.message.setToolTip('')
        self._update_controls()

    def set_steps(self, steps, error=None):
        self.clear()
        self.steps = tuple(steps)
        self.selector.blockSignals(True)
        for index, step in enumerate(self.steps):
            self.selector.addItem(tr('{number}. {title}', number=index + 1, title=step.title))
        self.selector.blockSignals(False)
        if self.steps:
            self.select_step(0)
        if error:
            self.message.setText(tr('生成未完成；详情见日志。'))
            self.message.setToolTip(error)
        self._update_controls()

    def select_step(self, index, *, playing=False):
        if not self.steps or not 0 <= index < len(self.steps):
            return
        if not playing:
            self.pause()
        self.index = index
        self.selector.blockSignals(True)
        self.selector.setCurrentIndex(index)
        self.selector.blockSignals(False)
        self.canvas.set_step(self.steps[index], index, len(self.steps))
        self._update_controls()

    def _update_controls(self):
        self.selector.setEnabled(bool(self.steps))
        self.previous_button.setEnabled(bool(self.steps) and self.index > 0)
        self.next_button.setEnabled(bool(self.steps) and self.index < len(self.steps) - 1)
        self.play_button.setEnabled(len(self.steps) > 1)
        self.save_button.setEnabled(bool(self.steps))

    def pause(self):
        self.timer.stop()
        self.play_button.setText(tr('播放'))

    def toggle_playback(self):
        if self.timer.isActive():
            self.pause()
        elif len(self.steps) > 1:
            if self.index == len(self.steps) - 1:
                self.select_step(0)
            self.play_button.setText(tr('暂停'))
            self.timer.start()

    def _advance(self):
        if self.index < len(self.steps) - 1:
            self.select_step(self.index + 1, playing=True)
        if self.index == len(self.steps) - 1:
            self.pause()

    def hideEvent(self, event):
        self.pause()
        super().hideEvent(event)

    def save_step(self):
        if not self.steps:
            return
        self.pause()
        step = self.canvas.step
        dialog = QFileDialog(self, tr('保存生成步骤'))
        dialog.setAcceptMode(QFileDialog.AcceptSave)
        dialog.setFileMode(QFileDialog.AnyFile)
        dialog.setNameFilter(tr('PNG 图片 (*.png)'))
        dialog.setDefaultSuffix('png')
        dialog.selectFile(f'qr_step_{self.index + 1:02}_{self.steps[self.index].key}.png')
        if dialog.exec() != QFileDialog.Accepted:
            return
        # A modal dialog can process input-change signals: never export stale data.
        if self.canvas.step is not step:
            return
        try:
            write_bytes(Path(dialog.selectedFiles()[0]), self.canvas.png_bytes())
            self.message.setText(tr('步骤图片已保存'))
        except (OSError, ValueError) as exc:
            self.message.setText(tr('保存失败'))
            QMessageBox.warning(self, tr('保存失败'), tr('无法保存文件，请检查路径和写入权限。\n{p0}', p0=exc))
