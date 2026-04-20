"""Application entry point."""
from __future__ import annotations

import faulthandler
import os
import sys

faulthandler.enable()

from PySide6.QtWidgets import QApplication, QMessageBox, QSystemTrayIcon

from . import APP_DISPLAY_NAME, APP_NAME
from .config import Config
from .icon import load_icon
from .main_window import MainWindow
from .tray import TrayIcon


def main() -> int:
    # Allow --cwd to set working directory (used by autostart launchers)
    argv = sys.argv[:]
    if "--cwd" in argv:
        i = argv.index("--cwd")
        if i + 1 < len(argv):
            try:
                os.chdir(argv[i + 1])
            except OSError:
                pass
            del argv[i:i + 2]

    app = QApplication(argv)
    app.setApplicationName(APP_NAME)
    app.setApplicationDisplayName(APP_DISPLAY_NAME)
    app.setQuitOnLastWindowClosed(False)  # tray keeps app alive when window hides

    icon = load_icon()
    if not icon.isNull():
        app.setWindowIcon(icon)

    config = Config()
    window = MainWindow(config, icon)

    tray: TrayIcon | None = None
    if QSystemTrayIcon.isSystemTrayAvailable():
        tray = TrayIcon(icon, window)
        tray.show()
    else:
        # No tray: fall back to "exit on close" so the app isn't orphaned
        config.close_behavior = "exit"
        app.setQuitOnLastWindowClosed(True)

    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
