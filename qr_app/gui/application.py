"""Create the Qt application, theme and main window."""

from pathlib import Path
import sys

from PySide6.QtGui import QFont
from PySide6.QtWidgets import QApplication

from qr_app import __version__
from qr_app.gui.window import MainWindow


def apply_theme(app: QApplication) -> None:
    app.setStyle("Fusion")
    app.setFont(QFont("PingFang SC" if sys.platform == "darwin" else "Microsoft YaHei", 11))
    app.setStyleSheet((Path(__file__).parent / "resources" / "theme.qss").read_text(encoding="utf-8"))


def run_desktop() -> int:
    app = QApplication([sys.argv[0]])
    app.setApplicationName("QR Workbench")
    app.setApplicationVersion(__version__)
    app.setOrganizationName("CS2PP")
    apply_theme(app)
    window = MainWindow()
    window.show()
    return app.exec()
