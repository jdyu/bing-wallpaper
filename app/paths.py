"""Cross-platform user data paths."""
from __future__ import annotations

import os
import sys
from pathlib import Path

from . import APP_NAME


def app_data_dir() -> Path:
    """Return the per-user data dir for this app, creating it if missing."""
    if sys.platform.startswith("win"):
        base = Path(os.environ.get("APPDATA") or (Path.home() / "AppData" / "Roaming"))
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME") or (Path.home() / ".config"))
    d = base / APP_NAME
    d.mkdir(parents=True, exist_ok=True)
    return d


def config_path() -> Path:
    return app_data_dir() / "config.ini"


def default_download_dir() -> Path:
    return Path.home() / "Pictures" / "BingWallpapers"


def icon_cache_path() -> Path:
    return app_data_dir() / "icon.png"
