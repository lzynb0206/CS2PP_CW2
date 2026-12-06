"""Translate desktop actions into service calls; keep widgets free of QR algorithms."""

from PyQt5.QtCore import QObject, Qt, pyqtSlot
from PyQt5.QtWidgets import QApplication, QMessageBox

from qr_app.core.encoder import matrix_text
from qr_app.core.specification import QRInputError, candidates, select_specification
from qr_app.gui.dialogs import InformationDialog, choose_export_path
from qr_app.gui.history import HistoryDialog
from qr_app.gui.appearance import AppearanceDialog, LargePreviewDialog
from qr_app.core.appearance import Appearance, PRESETS
from qr_app.services.files import export_image
from qr_app.services.generation import generate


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
        """Preview settings and capacity without recording a generation request."""
        spec = self.display_specification()
        try:
            count = len(self.window.input_text().encode("iso-8859-1"))
            self.window.capacity.setText(f'{count} / {spec.capacity} bytes' + (' · over capacity' if count > spec.capacity else ""))
        except UnicodeEncodeError:
            count = 0
            self.window.capacity.setText('Unsupported characters')
        summary = f'Current: V{spec.version} / {spec.ecc_level} · {spec.size} × {spec.size}. '
        notice = summary
        if count > spec.capacity:
            summary += '\nOver capacity. Adjust the settings.'
            notice += 'Insufficient capacity. Shorten the input or change the version / correction level. '
        elif self.window.version_selector.currentData() is None and spec.version == 2:
            summary += '\nAutomatically using V2.'
            notice += 'Input exceeds V1 capacity at this level; V2 is selected automatically. '
        if self.window.ecc_selector.currentData() is None:
            notice += 'Automatic correction uses the lowest level, L, as required by the brief.'
        elif spec.ecc_level != "L":
            notice += 'Higher correction levels reduce text capacity.'
        explanation = notice + '\n\nByte capacity:\nV1: L 17 / M 14 / Q 11 / H 7 bytes\nV2: L 32 / M 26 / Q 20 / H 14 bytes'
        self.window.spec_notice.setText(summary)
        self.window.spec_notice.setToolTip(explanation)
        self.window.spec_help.setToolTip(explanation)
        self.window.spec_help.setAccessibleDescription(explanation)
        preset = next((item.name for item in PRESETS.values() if item.appearance == self.appearance), 'Custom')
        pixels = self.appearance.pixels_for(spec.size)
        self.window.appearance_summary.setText(preset)
        self.window.export_summary.setText(f'Export {pixels} × {pixels} px')
        self.window.quiet_summary.setText(f'Quiet zone {self.appearance.quiet_zone} modules')
        self.window.contrast_summary.setText(f'Contrast {self.appearance.contrast:.2f}:1')

    @pyqtSlot()
    def spec_changed(self):
        self.reset_result()
        self.update_capacity()
        self.window.set_status('Version or correction level changed · generate the QR code again.')

    @pyqtSlot()
    def show_decoder(self):
        # Image imports leave the current generation result and history intact.
        from qr_app.gui.decoding import DecodeDialog
        if self.decode_dialog is None:
            self.decode_dialog = DecodeDialog(self.window)
        self.decode_dialog.show()
        self.decode_dialog.raise_()
        self.decode_dialog.activateWindow()

    @pyqtSlot()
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
        self.window.process.clear()
        self.window.specification.setText('Not generated')
        self.window.specification.setToolTip('')
        self.window.save_image_button.setEnabled(False)
        self.window.save_action.setEnabled(False)
        self.window.large_preview_button.setEnabled(False)
        self.window.result_badge.setText('Ready to generate')

    @pyqtSlot()
    def input_changed(self):
        self.reset_result()
        self.update_capacity()
        self.window.set_status('Input changed · generate a new QR code.')

    @pyqtSlot()
    def mask_changed(self):
        self.reset_result()
        self.window.set_status('Mask setting changed · generate the QR code again.')

    @pyqtSlot()
    def generate(self):
        self.reset_result()
        try:
            self.outcome = generate(self.window.input_text(), history=self.history_store,
                                    appearance=self.appearance, options={"large_text": self.large_text},
                                    mask=self.window.mask_selector.currentData(),
                                    version=self.window.version_selector.currentData(),
                                    ecc_level=self.window.ecc_selector.currentData())
            self.window.trace.setPlainText(self.outcome.log.message())
            self.window.process.set_steps(self.outcome.log.steps, self.outcome.error)
            if self.outcome.qr is not None:
                qr = self.outcome.qr
                self.window.mask_scores.set_result(qr, self.window.mask_selector.currentData() is None)
                self.window.specification.setText(f"V{qr.version} / {qr.ecc_level} / MASK {qr.mask}")
                self.window.specification.setToolTip(f"VERSION {qr.version} / ECC {qr.ecc_level} / MASK {qr.mask}")
            if not self.outcome.successful:
                self.window.result_badge.setText('Generation failed')
                self.window.set_status(f'Generation failed · {self.outcome.error}', error=True)
                self.update_history()
                return
            self.window.preview.set_png(self.outcome.png, self.outcome.modules)
            self.window.matrix_view.setPlainText(matrix_text(self.outcome.qr.matrix))
            self.window.save_image_button.setEnabled(True)
            self.window.save_action.setEnabled(True)
            self.window.large_preview_button.setEnabled(True)
            self.window.result_badge.setText('Generated')
            self.window.set_status(f'Generated    ·    Capacity {qr.specification.capacity} bytes    ·    Penalty\xa0{qr.mask_scores[qr.mask].total}')
            if self.appearance.warnings():
                self.window.set_status('Generated · ' + " ".join(self.appearance.warnings()))
            self.update_history()
        except (OSError, ValueError, RuntimeError) as exc:
            self.reset_result()
            self.window.result_badge.setText('Generation failed')
            self.window.set_status(f'Unable to generate QR code · {exc}', error=True)

    def update_history(self):
        if self.outcome.history_error:
            self.window.set_status(self.window.status_message + '\nHistory not saved · ' + self.outcome.history_error, error=True)
        if self.history_dialog is not None and self.history_dialog.isVisible():
            self.history_dialog.refresh()

    @pyqtSlot()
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
        self.window.set_status('Appearance applied · generate the QR code again.' if changed else 'Interface settings applied.')

    @pyqtSlot()
    def show_large_preview(self):
        if self.outcome is None or not self.outcome.successful:
            return
        if self.large_preview_dialog is not None:
            self.large_preview_dialog.close()
            self.large_preview_dialog.deleteLater()
        self.large_preview_dialog = LargePreviewDialog(self.outcome, self.window)
        self.large_preview_dialog.show()

    @pyqtSlot()
    def show_history(self):
        if self.history_dialog is None:
            self.history_dialog = HistoryDialog(self.history_store, self.window)
        else:
            self.history_dialog.refresh()
        self.history_dialog.show()
        self.history_dialog.raise_()
        self.history_dialog.activateWindow()

    @pyqtSlot()
    def clear(self):
        self.window.text_input.clear()
        self.reset_result()
        self.update_capacity()
        self.window.set_status('Input and results cleared.')
        self.window.text_input.setFocus()

    @pyqtSlot()
    def load_sample(self):
        self.window.text_input.setPlainText(self.window.samples.currentData())
        self.generate()
        self.window.text_input.setFocus()

    @pyqtSlot()
    def save_image(self):
        if self.outcome is None or not self.outcome.successful:
            return
        path = choose_export_path(self.window)
        if path is None:
            return
        try:
            export_image(self.outcome, path)
        except (OSError, ValueError) as exc:
            self.window.set_status(f'Save failed · {exc}', error=True)
            QMessageBox.warning(self.window, 'Save failed', f'Unable to save the file. Check the path and write permissions.\n{exc}')
            return
        self.window.set_status(f'Saved · {path}')
