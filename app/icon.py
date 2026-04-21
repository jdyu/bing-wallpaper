"""Load the bundled app icon, with a safe style fallback."""
from __future__ import annotations

from pathlib import Path

from PySide6.QtGui import QIcon, QPixmap
from PySide6.QtWidgets import QApplication, QStyle

ICON_PATH = Path(__file__).resolve().parent / "resources" / "icon.png"


def load_icon() -> QIcon:
    """Return the app icon bundled at app/resources/icon.png."""
    if ICON_PATH.exists() and ICON_PATH.stat().st_size > 0:
        pix = QPixmap(str(ICON_PATH))
        if not pix.isNull():
            return QIcon(pix)

    app = QApplication.instance()
    if app is not None:
        return app.style().standardIcon(QStyle.SP_ComputerIcon)
    return QIcon()
