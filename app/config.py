"""INI-backed configuration."""
from __future__ import annotations

import configparser
from pathlib import Path
from typing import Literal

from .paths import config_path, default_download_dir

CloseBehavior = Literal["minimize", "exit"]

SECTION = "General"


class Config:
    def __init__(self, path: Path | None = None) -> None:
        self.path = Path(path) if path else config_path()
        self._cp = configparser.ConfigParser()
        self._load()

    def _load(self) -> None:
        if self.path.exists():
            try:
                self._cp.read(self.path, encoding="utf-8")
            except configparser.Error:
                self._cp = configparser.ConfigParser()
        if not self._cp.has_section(SECTION):
            self._cp.add_section(SECTION)

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.path, "w", encoding="utf-8") as f:
            self._cp.write(f)

    # --- typed accessors ---
    @property
    def download_dir(self) -> Path:
        v = self._cp.get(SECTION, "download_dir", fallback="")
        return Path(v) if v else default_download_dir()

    @download_dir.setter
    def download_dir(self, v: Path | str) -> None:
        self._cp.set(SECTION, "download_dir", str(v))

    @property
    def close_behavior(self) -> CloseBehavior:
        v = self._cp.get(SECTION, "close_behavior", fallback="minimize").strip().lower()
        return "exit" if v == "exit" else "minimize"

    @close_behavior.setter
    def close_behavior(self, v: CloseBehavior) -> None:
        self._cp.set(SECTION, "close_behavior", "exit" if v == "exit" else "minimize")

    @property
    def autostart(self) -> bool:
        return self._cp.getboolean(SECTION, "autostart", fallback=False)

    @autostart.setter
    def autostart(self, v: bool) -> None:
        self._cp.set(SECTION, "autostart", "true" if v else "false")
