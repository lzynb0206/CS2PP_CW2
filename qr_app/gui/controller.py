"""Translate desktop actions into service calls; keep widgets free of QR algorithms."""

from PySide6.QtCore import QObject, Slot
from PySide6.QtWidgets import QMessageBox

from qr_app.core.encoder import MAX_BYTES, matrix_text
from qr_app.gui.dialogs import InformationDialog, choose_export_path
from qr_app.gui.history import HistoryDialog
from qr_app.services.files import export_image, export_log
from qr_app.services.generation import generate


class WorkbenchController(QObject):
    def __init__(self, window, history_store):
        super().__init__(window)
        self.window = window
        self.outcome = None
        self.information_dialog = None
        self.history_store = history_store
        self.history_dialog = None
        window.generate_button.clicked.connect(self.generate)
        window.clear_button.clicked.connect(self.clear)
        window.load_sample_button.clicked.connect(self.load_sample)
        window.text_input.textChanged.connect(self.input_changed)
        window.save_image_button.clicked.connect(self.save_image)
        window.save_log_button.clicked.connect(self.save_log)
        window.information_button.clicked.connect(self.show_information)
        window.history_button.clicked.connect(self.show_history)

    def reset_result(self):
        self.outcome = None
        self.window.preview.set_png(None)
        self.window.trace.clear()
        self.window.matrix_view.clear()
        self.window.save_image_button.setEnabled(False)
        self.window.save_log_button.setEnabled(False)
        self.window.save_action.setEnabled(False)
        self.window.result_badge.setText("等待生成")

    @Slot()
    def input_changed(self):
        self.reset_result()
        text = self.window.input_text()
        try:
            size = len(text.encode("iso-8859-1"))
            self.window.capacity.setText(f"{size} / {MAX_BYTES} 字节" + (" · 超出容量" if size > MAX_BYTES else ""))
        except UnicodeEncodeError:
            self.window.capacity.setText("包含 ISO-8859-1 不支持的字符")
        self.window.set_status("输入已修改 · 请生成新的二维码。")

    @Slot()
    def generate(self):
        self.reset_result()
        try:
            self.outcome = generate(self.window.input_text(), history=self.history_store)
            self.window.trace.setPlainText(self.outcome.log.text())
            self.window.save_log_button.setEnabled(True)
            if not self.outcome.successful:
                self.window.result_badge.setText("生成失败")
                self.window.set_status(f"生成失败 · {self.outcome.error}", error=True)
                self.update_history()
                return
            self.window.preview.set_png(self.outcome.png)
            self.window.matrix_view.setPlainText(matrix_text(self.outcome.qr.matrix))
            self.window.save_image_button.setEnabled(True)
            self.window.save_action.setEnabled(True)
            self.window.result_badge.setText("生成成功")
            self.window.set_status("生成成功 · 可扫描预览或保存 PNG；日志已记录完整编码过程。")
            self.update_history()
        except (OSError, ValueError, RuntimeError) as exc:
            self.reset_result()
            self.window.result_badge.setText("生成失败")
            self.window.set_status(f"无法生成二维码 · {exc}", error=True)

    def update_history(self):
        if self.outcome.history_error:
            self.window.set_status(self.window.status.text() + "\n历史未保存 · " + self.outcome.history_error, error=True)
        if self.history_dialog is not None and self.history_dialog.isVisible():
            self.history_dialog.refresh()

    @Slot()
    def show_history(self):
        if self.history_dialog is None:
            self.history_dialog = HistoryDialog(self.history_store, self.window)
        else:
            self.history_dialog.refresh()
        self.history_dialog.show()
        self.history_dialog.raise_()
        self.history_dialog.activateWindow()

    @Slot()
    def clear(self):
        self.window.text_input.clear()
        self.reset_result()
        self.window.capacity.setText(f"0 / {MAX_BYTES} 字节")
        self.window.set_status("已清除输入与结果。")
        self.window.text_input.setFocus()

    @Slot()
    def load_sample(self):
        self.window.text_input.setPlainText(self.window.samples.currentData())
        self.window.text_input.setFocus()

    @Slot()
    def save_image(self):
        self._save(image=True)

    @Slot()
    def save_log(self):
        self._save(image=False)

    def _save(self, image: bool):
        if self.outcome is None or (image and not self.outcome.successful):
            return
        path = choose_export_path(self.window, image)
        if path is None:
            return
        try:
            if image:
                export_image(self.outcome, path)
            else:
                export_log(self.outcome, path)
        except (OSError, ValueError) as exc:
            self.window.set_status(f"保存失败 · {exc}", error=True)
            QMessageBox.warning(self.window, "保存失败", f"无法保存文件，请检查路径和写入权限。\n{exc}")
            return
        self.window.set_status(f"已保存 · {path}")

    @Slot()
    def show_information(self):
        if self.information_dialog is None:
            self.information_dialog = InformationDialog(self.window)
        self.information_dialog.show()
        self.information_dialog.raise_()
        self.information_dialog.activateWindow()
