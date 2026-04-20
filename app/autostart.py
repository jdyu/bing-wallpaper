"""Cross-platform autostart: Windows registry Run key / macOS LaunchAgent."""
from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import List

from . import APP_NAME

_LAUNCH_LABEL = "com.user.bingwallpaper.gui"


def _command() -> List[str]:
    """Command line that relaunches this app with the GUI.

    - Frozen (PyInstaller): [sys.executable]
    - Source: [python, -m, app] run from the project directory
    """
    if getattr(sys, "frozen", False):
        return [sys.executable]
    # Project dir is parent of the `app` package
    project_dir = str(Path(__file__).resolve().parent.parent)
    return [sys.executable, "-m", "app", "--cwd", project_dir]


# --------- Windows ---------

def _win_set(enabled: bool) -> None:
    import winreg  # type: ignore
    key_path = r"Software\Microsoft\Windows\CurrentVersion\Run"
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_SET_VALUE | winreg.KEY_READ) as k:
        if enabled:
            cmd = _command()
            # Quote args with spaces
            quoted = " ".join(f'"{a}"' if " " in a else a for a in cmd)
            winreg.SetValueEx(k, APP_NAME, 0, winreg.REG_SZ, quoted)
        else:
            try:
                winreg.DeleteValue(k, APP_NAME)
            except FileNotFoundError:
                pass


def _win_is_enabled() -> bool:
    import winreg  # type: ignore
    key_path = r"Software\Microsoft\Windows\CurrentVersion\Run"
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path) as k:
            winreg.QueryValueEx(k, APP_NAME)
            return True
    except FileNotFoundError:
        return False


# --------- macOS ---------

def _mac_plist_path() -> Path:
    return Path.home() / "Library" / "LaunchAgents" / f"{_LAUNCH_LABEL}.plist"


def _mac_set(enabled: bool) -> None:
    path = _mac_plist_path()
    if enabled:
        path.parent.mkdir(parents=True, exist_ok=True)
        args = "".join(f"        <string>{_xml_escape(a)}</string>\n" for a in _command())
        plist = (
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            '<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" '
            '"http://www.apple.com/DTDs/PropertyList-1.0.dtd">\n'
            '<plist version="1.0">\n'
            '<dict>\n'
            f'    <key>Label</key>\n    <string>{_LAUNCH_LABEL}</string>\n'
            '    <key>ProgramArguments</key>\n'
            f'    <array>\n{args}    </array>\n'
            '    <key>RunAtLoad</key>\n    <true/>\n'
            '    <key>ProcessType</key>\n    <string>Interactive</string>\n'
            '</dict>\n'
            '</plist>\n'
        )
        path.write_text(plist, encoding="utf-8")
    else:
        try:
            path.unlink()
        except FileNotFoundError:
            pass


def _mac_is_enabled() -> bool:
    return _mac_plist_path().exists()


def _xml_escape(s: str) -> str:
    return (
        s.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )


# --------- Public API ---------

def set_enabled(enabled: bool) -> None:
    if sys.platform.startswith("win"):
        _win_set(enabled)
    elif sys.platform == "darwin":
        _mac_set(enabled)
    else:
        # Linux etc.: XDG autostart .desktop — not required per spec; no-op.
        pass


def is_enabled() -> bool:
    if sys.platform.startswith("win"):
        return _win_is_enabled()
    elif sys.platform == "darwin":
        return _mac_is_enabled()
    return False
