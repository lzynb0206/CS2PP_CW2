"""Native export dialog with suffix handling and overwrite confirmation."""

from pathlib import Path

from qr_app.gui.localization import QDialog, QFileDialog
from qr_app.i18n import message as tr


def choose_export_path(parent, image: bool) -> Path | None:
    """Qt supplies suffix handling and an overwrite confirmation before accepting."""
    dialog = QFileDialog(parent, tr('保存二维码图片') if image else tr('保存编码日志'))
    dialog.setAcceptMode(QFileDialog.AcceptSave)
    dialog.setFileMode(QFileDialog.AnyFile)
    dialog.setNameFilter(tr('PNG 图片 (*.png)') if image else tr('文本日志 (*.txt)'))
    dialog.setDefaultSuffix("png" if image else "txt")
    dialog.selectFile("qr.png" if image else "qr_log.txt")
    if dialog.exec() != QDialog.Accepted:
        return None
    return Path(dialog.selectedFiles()[0])
