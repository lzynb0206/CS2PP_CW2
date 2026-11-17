"""Crisp QR preview: integer module sizing with the PNG's quiet zone intact."""

from PySide6.QtCore import QRect, Qt
from PySide6.QtGui import QColor, QPainter, QPixmap

from qr_app.gui.localization import QWidget, language, display
from qr_app.i18n import message as tr


class QRPreview(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(220, 220)
        self.setAccessibleName(tr('二维码预览'))
        language.changed.connect(self.update)
        self._image = QPixmap()
        self._modules = 29
        self.empty_text = tr('等待生成二维码\n输入文字后点击「生成二维码」')

    def set_png(self, png: bytes | None, modules: int = 29) -> None:
        self._modules = modules
        self._image = QPixmap()
        if png is not None and not self._image.loadFromData(png, "PNG"):
            raise ValueError("Unable to display the generated PNG.")
        self.update()

    @property
    def has_image(self) -> bool:
        return not self._image.isNull()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor("#ffffff"))
        if self._image.isNull():
            painter.setPen(QColor("#666666"))
            painter.drawText(self.rect(), Qt.AlignCenter, display(self.empty_text))
            return
        module_size = max(1, (min(self.width(), self.height()) - 20) // self._modules)
        edge = module_size * self._modules
        target = QRect((self.width() - edge) // 2, (self.height() - edge) // 2, edge, edge)
        painter.setRenderHint(QPainter.SmoothPixmapTransform, False)
        painter.drawPixmap(target, self._image)
