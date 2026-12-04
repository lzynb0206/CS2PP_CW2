"""Translate desktop actions into service calls; keep widgets free of QR algorithms."""

from PySide6.QtCore import QObject, Slot
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt

from qr_app.core.encoder import matrix_text
from qr_app.core.specification import QRInputError, candidates, select_specification
from qr_app.gui.dialogs import InformationDialog, choose_export_path
from qr_app.gui.history import HistoryDialog
from qr_app.gui.appearance import AppearanceDialog, LargePreviewDialog
from qr_app.core.appearance import Appearance, PRESETS
from qr_app.services.files import export_image, export_log
from qr_app.services.generation import generate
from qr_app.gui.localization import QMessageBox, language
from qr_app.i18n import join_text, message as tr


class WorkbenchController(QObject):
    def __init__(self, window, history_store):
        super().__init__(window)
        self.window = window
        self.outcome = None
        self.history_store = history_store
        self.history_dialog = None
        self.appearance = Appearance()
        self.large_text = False
        self.appearance_dialog = None
        self.large_preview_dialog = None
        self.decode_dialog = None
        self.information_dialog = None
        window.decode_button.clicked.connect(self.show_decoder)
        window.information_button.clicked.connect(self.show_information)
        window.generate_button.clicked.connect(self.generate)
        window.clear_button.clicked.connect(self.clear)
        window.load_sample_button.clicked.connect(self.load_sample)
        window.text_input.textChanged.connect(self.input_changed)
        window.save_image_button.clicked.connect(self.save_image)
        window.save_log_button.clicked.connect(self.save_log)
        window.history_button.clicked.connect(self.show_history)
        window.appearance_button.clicked.connect(self.show_appearance)
        window.large_preview_button.clicked.connect(self.show_large_preview)
        window.mask_selector.currentIndexChanged.connect(self.mask_changed)
        window.version_selector.currentIndexChanged.connect(self.spec_changed)
        window.ecc_selector.currentIndexChanged.connect(self.spec_changed)
        self.update_capacity()

    def display_specification(self):
        version = self.window.version_selector.currentData()
        level = self.window.ecc_selector.currentData()
        try:
            count = len(self.window.input_text().encode("iso-8859-1"))
        except UnicodeEncodeError:
            count = 0
        try:
            return select_specification(count, version, level)
        except QRInputError:
            return max(candidates(version, level), key=lambda item: item.capacity)

    def update_capacity(self):
        """Codex-assisted extension: preview effective settings without generating/history."""
        spec = self.display_specification()
        try:
            count = len(self.window.input_text().encode("iso-8859-1"))
            self.window.capacity.setText(tr('{p0} / {p1} 字节', p0=count, p1=spec.capacity) + (tr(' · 超出容量') if count > spec.capacity else ""))
        except UnicodeEncodeError:
            count = 0
            self.window.capacity.setText(tr('字符不受支持'))
        summary = tr('当前：V{p0} / {p1} · {p2} × {p3}。', p0=spec.version, p1=spec.ecc_level, p2=spec.size, p3=spec.size)
        notice = tr('当前：V{p0} / {p1} · {p2} × {p3}。', p0=spec.version, p1=spec.ecc_level, p2=spec.size, p3=spec.size)
        if count > spec.capacity:
            summary += "\n" + tr('输入超出容量，请调整参数。')
            notice += tr('容量不足，请缩短输入或调整版本/纠错等级。')
        elif self.window.version_selector.currentData() is None and spec.version == 2:
            summary += "\n" + tr('自动使用 V2。')
            notice += tr('输入超出 V1 的所选等级容量，自动使用 V2。')
        if self.window.ecc_selector.currentData() is None:
            notice += tr('自动纠错按作业要求采用最低等级 L。')
        elif spec.ecc_level != "L":
            notice += tr('较高纠错等级会减少可存文字容量。')
        explanation = notice + "\n\n" + tr('Byte 容量：\nV1：L 17 / M 14 / Q 11 / H 7 字节\nV2：L 32 / M 26 / Q 20 / H 14 字节')
        self.window.spec_notice.setText(summary)
        self.window.spec_notice.setToolTip(explanation)
        self.window.spec_help.setToolTip(explanation)
        self.window.spec_help.setAccessibleDescription(explanation)
        preset = next((item.name for item in PRESETS.values() if item.appearance == self.appearance), tr('自定义'))
        pixels = self.appearance.pixels_for(spec.size)
        self.window.appearance_summary.setText(preset)
        self.window.export_summary.setText(tr('导出 {p0} × {p1} px', p0=pixels, p1=pixels))
        self.window.quiet_summary.setText(tr('留白 {p0} 模块', p0=self.appearance.quiet_zone))
        self.window.contrast_summary.setText(tr('对比度 {p0:.2f}:1', p0=self.appearance.contrast))

    @Slot()
    def spec_changed(self):
        self.reset_result()
        self.update_capacity()
        self.window.set_status(tr('版本或纠错等级已修改 · 请重新生成二维码。'))

    @Slot()
    def show_decoder(self):
        # Codex-assisted extension; imports do not modify generation state/history.
        from qr_app.gui.decoding import DecodeDialog
        if self.decode_dialog is None:
            self.decode_dialog = DecodeDialog(self.window)
        self.decode_dialog.show()
        self.decode_dialog.raise_()
        self.decode_dialog.activateWindow()

    @Slot()
    def show_information(self):
        if self.information_dialog is None:
            self.information_dialog = InformationDialog(self.window)
        self.information_dialog.show()
        self.information_dialog.raise_()
        self.information_dialog.activateWindow()

    def reset_result(self):
        if self.large_preview_dialog is not None:
            self.large_preview_dialog.close()
        self.outcome = None
        self.window.preview.set_png(None)
        self.window.trace.clear()
        self.window.matrix_view.clear()
        self.window.mask_scores.clear()
        self.window.specification.setText(tr('待生成'))
        self.window.specification.setToolTip('')
        self.window.save_image_button.setEnabled(False)
        self.window.save_log_button.setEnabled(False)
        self.window.save_action.setEnabled(False)
        self.window.large_preview_button.setEnabled(False)
        self.window.result_badge.setText(tr('等待生成'))

    @Slot()
    def input_changed(self):
        self.reset_result()
        self.update_capacity()
        self.window.set_status(tr('输入已修改 · 请生成新的二维码。'))

    @Slot()
    def mask_changed(self):
        self.reset_result()
        self.window.set_status(tr('掩码设置已修改 · 请重新生成二维码。'))

    @Slot()
    def generate(self):
        self.reset_result()
        try:
            self.outcome = generate(self.window.input_text(), history=self.history_store,
                                    appearance=self.appearance, options={"large_text": self.large_text},
                                    mask=self.window.mask_selector.currentData(),
                                    version=self.window.version_selector.currentData(),
                                    ecc_level=self.window.ecc_selector.currentData())
            self.window.trace.setPlainText(self.outcome.log.message())
            self.window.save_log_button.setEnabled(True)
            if self.outcome.qr is not None:
                qr = self.outcome.qr
                self.window.mask_scores.set_result(qr, self.window.mask_selector.currentData() is None)
                self.window.specification.setText(f"V{qr.version} / {qr.ecc_level} / MASK {qr.mask}")
                self.window.specification.setToolTip(f"VERSION {qr.version} / ECC {qr.ecc_level} / MASK {qr.mask}")
            if not self.outcome.successful:
                self.window.result_badge.setText(tr('生成失败'))
                self.window.set_status(tr('生成失败 · {p0}', p0=self.outcome.error), error=True)
                self.update_history()
                return
            self.window.preview.set_png(self.outcome.png, self.outcome.modules)
            self.window.matrix_view.setPlainText(matrix_text(self.outcome.qr.matrix))
            self.window.save_image_button.setEnabled(True)
            self.window.save_action.setEnabled(True)
            self.window.large_preview_button.setEnabled(True)
            self.window.result_badge.setText(tr('生成成功'))
            self.window.set_status(tr('生成成功    ·    容量 {p0} 字节    ·    总罚分 {p1}', p0=qr.specification.capacity, p1=qr.mask_scores[qr.mask].total))
            if self.appearance.warnings():
                self.window.set_status(tr('生成成功 · ') + join_text(" ", self.appearance.warnings()))
            self.update_history()
        except (OSError, ValueError, RuntimeError) as exc:
            self.reset_result()
            self.window.result_badge.setText(tr('生成失败'))
            self.window.set_status(tr('无法生成二维码 · {p0}', p0=exc), error=True)

    def update_history(self):
        if self.outcome.history_error:
            self.window.set_status(self.window.status_message + tr('\n历史未保存 · ') + self.outcome.history_error, error=True)
        if self.history_dialog is not None and self.history_dialog.isVisible():
            self.history_dialog.refresh()

    @Slot()
    def show_appearance(self):
        if self.appearance_dialog is not None:
            self.appearance_dialog.raise_()
            return
        matrix = self.outcome.qr.matrix if self.outcome and self.outcome.successful else None
        dialog = AppearanceDialog(self.appearance, self.large_text, matrix, self.window,
                                  symbol_size=self.display_specification().size)
        self.appearance_dialog = dialog
        dialog.setAttribute(Qt.WA_DeleteOnClose)
        dialog.accepted.connect(lambda: self.apply_appearance(dialog))
        dialog.finished.connect(self.appearance_closed)
        dialog.show()

    def appearance_closed(self):
        self.appearance_dialog = None

    def apply_appearance(self, dialog):
        style = dialog.selected_style()
        changed = style != self.appearance
        self.appearance = style
        self.large_text = dialog.large_text.isChecked()
        # Import here to keep the application/window/controller dependency acyclic.
        from qr_app.gui.application import apply_theme
        apply_theme(QApplication.instance(), self.large_text)
        for widget in (self.window.trace, self.window.matrix_view):
            font = widget.font()
            font.setPointSize(13 if self.large_text else 10)
            widget.setFont(font)
        self.update_capacity()
        if changed:
            self.reset_result()
        self.window.set_status(tr('外观设置已应用 · 请重新生成二维码。') if changed else tr('界面设置已应用。'))

    @Slot()
    def show_large_preview(self):
        if self.outcome is None or not self.outcome.successful:
            return
        if self.large_preview_dialog is not None:
            self.large_preview_dialog.close()
            self.large_preview_dialog.deleteLater()
        self.large_preview_dialog = LargePreviewDialog(self.outcome, self.window)
        self.large_preview_dialog.show()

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
        self.update_capacity()
        self.window.set_status(tr('已清除输入与结果。'))
        self.window.text_input.setFocus()

    @Slot()
    def load_sample(self):
        self.window.text_input.setPlainText(self.window.samples.currentData())
        self.generate()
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
                export_log(self.outcome, path, language=language.code)
        except (OSError, ValueError) as exc:
            self.window.set_status(tr('保存失败 · {p0}', p0=exc), error=True)
            QMessageBox.warning(self.window, tr('保存失败'), tr('无法保存文件，请检查路径和写入权限。\n{p0}', p0=exc))
            return
        self.window.set_status(tr('已保存 · {p0}', p0=path))
