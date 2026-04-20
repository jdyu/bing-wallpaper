"""Settings dialog: autostart + close behavior."""
from __future__ import annotations

from PySide6.QtWidgets import (
    QButtonGroup,
    QCheckBox,
    QDialog,
    QDialogButtonBox,
    QGroupBox,
    QLabel,
    QMessageBox,
    QRadioButton,
    QVBoxLayout,
)

from . import autostart
from .config import Config


class SettingsDialog(QDialog):
    def __init__(self, config: Config, parent=None) -> None:
        super().__init__(parent)
        self.config = config
        self.setWindowTitle("设置")
        self.setMinimumWidth(360)

        layout = QVBoxLayout(self)

        # Autostart
        self.autostart_cb = QCheckBox("开机时启动")
        self.autostart_cb.setChecked(self.config.autostart)
        layout.addWidget(self.autostart_cb)

        # Close behavior
        close_box = QGroupBox("关闭窗口时")
        cb_layout = QVBoxLayout(close_box)
        self.rb_minimize = QRadioButton("最小化到托盘")
        self.rb_exit = QRadioButton("退出程序")
        grp = QButtonGroup(self)
        grp.addButton(self.rb_minimize)
        grp.addButton(self.rb_exit)
        if self.config.close_behavior == "exit":
            self.rb_exit.setChecked(True)
        else:
            self.rb_minimize.setChecked(True)
        cb_layout.addWidget(self.rb_minimize)
        cb_layout.addWidget(self.rb_exit)
        layout.addWidget(close_box)

        # Hint
        hint = QLabel(
            "配置文件保存在系统用户目录下，修改后立即生效。"
        )
        hint.setStyleSheet("color:#888;")
        hint.setWordWrap(True)
        layout.addWidget(hint)

        # Buttons
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self._save)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _save(self) -> None:
        want_autostart = self.autostart_cb.isChecked()
        want_close = "exit" if self.rb_exit.isChecked() else "minimize"

        # Apply autostart change first — it can fail (permissions on Windows etc.)
        if want_autostart != self.config.autostart:
            try:
                autostart.set_enabled(want_autostart)
            except Exception as e:
                QMessageBox.critical(self, "无法修改开机启动", str(e))
                return

        self.config.autostart = want_autostart
        self.config.close_behavior = want_close  # type: ignore[assignment]
        self.config.save()
        self.accept()
