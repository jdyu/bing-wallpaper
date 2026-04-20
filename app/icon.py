"""Load app icon: cached Bing favicon, with safe fallback."""
from __future__ import annotations

from pathlib import Path

import requests
from PySide6.QtGui import QIcon, QPixmap
from PySide6.QtWidgets import QStyle, QApplication

from .paths import icon_cache_path

BING_ICON_URL = "https://www.bing.com/sa/simg/favicon-trans-bg-blue-mg.ico"


def load_icon() -> QIcon:
    """Return an app icon. Uses cached Bing favicon, fetching it once on first run."""
    path = icon_cache_path()
    if not path.exists() or path.stat().st_size == 0:
        try:
            _download_icon(path)
        except Exception:
            pass  # fall through to style icon

    if path.exists() and path.stat().st_size > 0:
        pix = QPixmap(str(path))
        if not pix.isNull():
            return QIcon(pix)

    app = QApplication.instance()
    if app is not None:
        return app.style().standardIcon(QStyle.SP_ComputerIcon)
    return QIcon()


def _download_icon(path: Path) -> None:
    r = requests.get(
        BING_ICON_URL,
        headers={"User-Agent": "Mozilla/5.0 BingWallpaperApp"},
        timeout=10,
    )
    r.raise_for_status()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(r.content)
