"""Create the Qt application, theme and main window.

The main window uses the version and ECC level selected at startup.
"""

from pathlib import Path
import re
import sys

from PyQt5.QtCore import QLocale, Qt
from PyQt5.QtGui import QColor, QPalette
from PyQt5.QtWidgets import QApplication

from qr_app import __version__
from qr_app.gui.window import MainWindow


def apply_theme(app: QApplication, large_text: bool = False) -> None:
    app.setStyle("Fusion")
    # Set native control defaults too, so an OS dark/accent theme cannot leak
    # blue highlights or dark popup backgrounds into the monochrome widgets.
    palette = QPalette()
    for role, color in {
        QPalette.Window: "#f5f5f5", QPalette.WindowText: "#242424",
        QPalette.Base: "#ffffff", QPalette.AlternateBase: "#f5f5f5",
        QPalette.Text: "#303030", QPalette.Button: "#f7f7f7",
        QPalette.ButtonText: "#333333", QPalette.Highlight: "#303030",
        QPalette.HighlightedText: "#ffffff", QPalette.PlaceholderText: "#929292",
        QPalette.ToolTipBase: "#262626", QPalette.ToolTipText: "#ffffff",
        QPalette.Light: "#ffffff", QPalette.Midlight: "#eeeeee",
        QPalette.Mid: "#b8b8b8", QPalette.Dark: "#777777",
        QPalette.Shadow: "#333333", QPalette.Link: "#333333",
        QPalette.LinkVisited: "#666666",
        QPalette.BrightText: "#000000",
    }.items():
        palette.setColor(role, QColor(color))
    palette.setColor(QPalette.Disabled, QPalette.Text, QColor("#aaaaaa"))
    palette.setColor(QPalette.Disabled, QPalette.ButtonText, QColor("#aaaaaa"))
    app.setPalette(palette)
    font = app.font()
    font.setPointSize(14 if large_text else 11)
    app.setFont(font)
    stylesheet = (Path(__file__).parent / "resources" / "theme.qss").read_text(encoding="utf-8")
    if large_text:
        stylesheet = re.sub(r"font-size: (\d+)px", lambda match: f"font-size: {round(int(match[1]) * 1.25)}px", stylesheet)
    app.setStyleSheet(stylesheet)


def run_desktop(history_store=None, mask=None, version=None, ecc_level=None) -> int:
    # Qt 5 requires these before creating QApplication for sharp HiDPI output.
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps)
    QLocale.setDefault(QLocale(QLocale.English))
    app = QApplication([sys.argv[0]])
    app.setApplicationName("QR Workbench")
    app.setApplicationVersion(__version__)
    app.setOrganizationName("CS2PP")
    apply_theme(app)
    window = MainWindow(history_store, mask, version, ecc_level)
    # Let the window manager fit the current screen, including its menu/task bars.
    # Keep normal restore, resize and multi-monitor behaviour available.
    window.showMaximized()
    return app.exec_()
