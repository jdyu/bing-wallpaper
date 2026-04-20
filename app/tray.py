"""System tray icon with context menu."""
from __future__ import annotations

from PySide6.QtGui import QAction, QIcon
from PySide6.QtWidgets import QMenu, QSystemTrayIcon

from . import APP_DISPLAY_NAME


class TrayIcon(QSystemTrayIcon):
    def __init__(self, icon: QIcon, main_window, parent=None) -> None:
        super().__init__(icon, parent)
        self.main_window = main_window
        self.setToolTip(APP_DISPLAY_NAME)

        menu = QMenu()
        show_act = QAction("显示主窗口", menu)
        show_act.triggered.connect(self._show)
        menu.addAction(show_act)

        settings_act = QAction("设置…", menu)
        settings_act.triggered.connect(self._settings)
        menu.addAction(settings_act)

        menu.addSeparator()
        quit_act = QAction("退出", menu)
        quit_act.triggered.connect(self._quit)
        menu.addAction(quit_act)

        self.setContextMenu(menu)
        self.activated.connect(self._on_activated)

    def _on_activated(self, reason) -> None:
        if reason in (QSystemTrayIcon.Trigger, QSystemTrayIcon.DoubleClick):
            self._show()

    def _show(self) -> None:
        self.main_window.showNormal()
        self.main_window.activateWindow()
        self.main_window.raise_()

    def _settings(self) -> None:
        self._show()
        self.main_window._open_settings()  # type: ignore[attr-defined]

    def _quit(self) -> None:
        from PySide6.QtWidgets import QApplication
        QApplication.instance().setProperty("forceQuit", True)
        QApplication.instance().quit()
