"""Exercise the Qt save dialog's suffix and cancel behavior without manual input."""

import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication, QFileDialog

from qr_app.gui.dialogs import choose_export_path


class DialogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_default_suffix_and_cancel(self):
        with tempfile.TemporaryDirectory() as directory:
            class AutomatedDialog(QFileDialog):
                cancel = False

                def __init__(self, *args, **kwargs):
                    super().__init__(*args, **kwargs)
                    self.setOption(QFileDialog.DontUseNativeDialog, True)
                    self.setDirectory(directory)

                def exec(self):
                    def finish():
                        if self.cancel:
                            self.reject()
                        else:
                            self.selectFile("saved")
                            self.accept()
                    QTimer.singleShot(0, finish)
                    return super().exec()

            with patch("qr_app.gui.dialogs.QFileDialog", AutomatedDialog):
                self.assertEqual(choose_export_path(None, True), Path(directory) / "saved.png")
                self.assertEqual(choose_export_path(None, False), Path(directory) / "saved.txt")
                AutomatedDialog.cancel = True
                self.assertIsNone(choose_export_path(None, True))
