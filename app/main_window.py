"""Main dialog: 7-day date list, preview, save location, download button."""
from __future__ import annotations

from pathlib import Path
from typing import List, Optional

from PySide6.QtCore import Qt, QThreadPool
from PySide6.QtGui import QAction, QIcon, QPixmap
from PySide6.QtWidgets import (
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMenuBar,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QSplitter,
    QStatusBar,
    QVBoxLayout,
    QWidget,
)

from . import APP_DISPLAY_NAME
from .api import WallpaperItem, download_to_file, fetch_archive, fetch_bytes
from .config import Config
from .workers import Worker


class MainWindow(QMainWindow):
    def __init__(self, config: Config, icon: QIcon, parent=None) -> None:
        super().__init__(parent)
        self.config = config
        self.pool = QThreadPool.globalInstance()
        self._items: List[WallpaperItem] = []
        self._current_pixmap: Optional[QPixmap] = None
        # Hold references to running workers so Python doesn't GC their signals
        # while the pool thread is still emitting from C++.
        self._workers: set = set()

        self.setWindowTitle(APP_DISPLAY_NAME)
        if not icon.isNull():
            self.setWindowIcon(icon)
        self.resize(900, 560)

        self._build_ui()
        self._build_menu()
        self.setStatusBar(QStatusBar(self))

        self.reload_archive()

    # ---------------- UI ----------------
    def _build_ui(self) -> None:
        central = QWidget(self)
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(10, 10, 10, 10)

        splitter = QSplitter(Qt.Horizontal)
        root.addWidget(splitter, 1)

        # Left: date list
        self.list_widget = QListWidget()
        self.list_widget.setMinimumWidth(220)
        self.list_widget.currentRowChanged.connect(self._on_select)
        splitter.addWidget(self.list_widget)

        # Right: preview + info
        right = QWidget()
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(0, 0, 0, 0)

        self.preview = QLabel("加载中…")
        self.preview.setAlignment(Qt.AlignCenter)
        self.preview.setMinimumSize(480, 270)
        self.preview.setStyleSheet("background:#222;color:#ccc;border:1px solid #444;")
        right_layout.addWidget(self.preview, 1)

        self.title_label = QLabel("")
        self.title_label.setWordWrap(True)
        self.title_label.setStyleSheet("font-weight:bold;")
        right_layout.addWidget(self.title_label)

        self.copyright_label = QLabel("")
        self.copyright_label.setWordWrap(True)
        self.copyright_label.setStyleSheet("color:#666;")
        right_layout.addWidget(self.copyright_label)

        splitter.addWidget(right)
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)

        # Save location row
        loc_row = QHBoxLayout()
        loc_row.addWidget(QLabel("保存到："))
        self.path_edit = QLineEdit(str(self.config.download_dir))
        self.path_edit.setReadOnly(True)
        loc_row.addWidget(self.path_edit, 1)
        browse_btn = QPushButton("浏览…")
        browse_btn.clicked.connect(self._on_browse)
        loc_row.addWidget(browse_btn)
        root.addLayout(loc_row)

        # Progress + download
        action_row = QHBoxLayout()
        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        self.progress.setTextVisible(True)
        action_row.addWidget(self.progress, 1)

        self.refresh_btn = QPushButton("刷新")
        self.refresh_btn.clicked.connect(self.reload_archive)
        action_row.addWidget(self.refresh_btn)

        self.download_btn = QPushButton("下载")
        self.download_btn.setDefault(True)
        self.download_btn.clicked.connect(self._on_download)
        self.download_btn.setEnabled(False)
        action_row.addWidget(self.download_btn)
        root.addLayout(action_row)

    def _build_menu(self) -> None:
        menubar = QMenuBar(self)
        self.setMenuBar(menubar)
        file_menu = menubar.addMenu("文件")
        open_dir_act = QAction("打开下载文件夹", self)
        open_dir_act.triggered.connect(self._open_download_dir)
        file_menu.addAction(open_dir_act)
        file_menu.addSeparator()
        settings_act = QAction("设置…", self)
        settings_act.triggered.connect(self._open_settings)
        file_menu.addAction(settings_act)
        file_menu.addSeparator()
        quit_act = QAction("退出", self)
        quit_act.triggered.connect(self._quit_app)
        file_menu.addAction(quit_act)

        help_menu = menubar.addMenu("帮助")
        about_act = QAction("关于", self)
        about_act.triggered.connect(self._about)
        help_menu.addAction(about_act)

    # ---------------- Worker helper ----------------
    def _start_worker(self, worker: Worker) -> None:
        self._workers.add(worker)
        worker.signals.finished.connect(lambda w=worker: self._workers.discard(w))
        self.pool.start(worker)

    # ---------------- Data ----------------
    def reload_archive(self) -> None:
        self.list_widget.clear()
        self.list_widget.addItem("正在加载列表…")
        self.list_widget.setEnabled(False)
        self.refresh_btn.setEnabled(False)
        self.download_btn.setEnabled(False)
        self.statusBar().showMessage("获取必应 7 日壁纸列表…")

        w = Worker(fetch_archive, 8)
        w.signals.result.connect(self._on_archive)
        w.signals.error.connect(self._on_archive_error)
        self._start_worker(w)

    def _on_archive(self, items) -> None:
        self._items = list(items)
        self.list_widget.clear()
        self.list_widget.setEnabled(True)
        self.refresh_btn.setEnabled(True)
        if not self._items:
            self.list_widget.addItem("（无数据）")
            self.statusBar().showMessage("列表为空", 5000)
            return
        for it in self._items:
            title_short = (it.title or it.copyright or "").split("(")[0].strip() or "(无标题)"
            QListWidgetItem(f"{it.date_iso}  —  {title_short}", self.list_widget)
        self.list_widget.setCurrentRow(0)
        self.statusBar().showMessage(f"加载 {len(self._items)} 条", 3000)

    def _on_archive_error(self, msg: str) -> None:
        self.list_widget.clear()
        self.list_widget.setEnabled(True)
        self.refresh_btn.setEnabled(True)
        self.list_widget.addItem(f"加载失败：{msg}")
        self.statusBar().showMessage("加载失败", 5000)

    def _on_select(self, row: int) -> None:
        if row < 0 or row >= len(self._items):
            self.download_btn.setEnabled(False)
            return
        item = self._items[row]
        self.title_label.setText(item.title or "(无标题)")
        self.copyright_label.setText(item.copyright or "")
        self.preview.setText("预览加载中…")
        self._current_pixmap = None
        self.download_btn.setEnabled(True)

        w = Worker(fetch_bytes, item.preview_url)
        w.signals.result.connect(lambda data, r=row: self._on_preview(r, data))
        w.signals.error.connect(lambda msg: self.preview.setText(f"预览加载失败：{msg}"))
        self._start_worker(w)

    def _on_preview(self, row: int, data: bytes) -> None:
        # Only apply if the row hasn't changed
        if row != self.list_widget.currentRow():
            return
        pix = QPixmap()
        if not pix.loadFromData(data):
            self.preview.setText("预览解析失败")
            return
        self._current_pixmap = pix
        self._render_preview()

    def resizeEvent(self, event) -> None:  # noqa: N802 (Qt naming)
        super().resizeEvent(event)
        self._render_preview()

    def _render_preview(self) -> None:
        if not self._current_pixmap:
            return
        scaled = self._current_pixmap.scaled(
            self.preview.size(),
            Qt.KeepAspectRatio,
            Qt.SmoothTransformation,
        )
        self.preview.setPixmap(scaled)

    # ---------------- Actions ----------------
    def _on_browse(self) -> None:
        start = str(self.config.download_dir)
        d = QFileDialog.getExistingDirectory(self, "选择保存文件夹", start)
        if d:
            self.path_edit.setText(d)
            self.config.download_dir = Path(d)
            self.config.save()

    def _on_download(self) -> None:
        row = self.list_widget.currentRow()
        if row < 0 or row >= len(self._items):
            return
        item = self._items[row]
        dest_dir = Path(self.path_edit.text() or str(self.config.download_dir))
        self.download_btn.setEnabled(False)
        self.progress.setRange(0, 0)  # indeterminate while downloading
        self.statusBar().showMessage(f"下载中：{item.filename}")

        w = Worker(download_to_file, item, dest_dir)
        w.signals.result.connect(self._on_download_done)
        w.signals.error.connect(self._on_download_error)
        self._start_worker(w)

    def _on_download_done(self, path: Path) -> None:
        self.progress.setRange(0, 100)
        self.progress.setValue(100)
        self.download_btn.setEnabled(True)
        self.statusBar().showMessage(f"已保存：{path}", 8000)
        QMessageBox.information(self, "下载完成", f"已保存到：\n{path}")

    def _on_download_error(self, msg: str) -> None:
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        self.download_btn.setEnabled(True)
        self.statusBar().showMessage("下载失败", 5000)
        QMessageBox.critical(self, "下载失败", msg)

    def _open_download_dir(self) -> None:
        from PySide6.QtGui import QDesktopServices
        from PySide6.QtCore import QUrl
        d = Path(self.path_edit.text() or str(self.config.download_dir))
        d.mkdir(parents=True, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(d)))

    def _open_settings(self) -> None:
        from .settings_dialog import SettingsDialog
        dlg = SettingsDialog(self.config, self)
        dlg.exec()

    def _about(self) -> None:
        from . import APP_VERSION
        QMessageBox.about(
            self,
            "关于",
            f"{APP_DISPLAY_NAME} v{APP_VERSION}\n\n必应壁纸下载器",
        )

    def _quit_app(self) -> None:
        from PySide6.QtWidgets import QApplication
        QApplication.instance().setProperty("forceQuit", True)
        QApplication.instance().quit()

    # ---------------- Close behavior ----------------
    def closeEvent(self, event) -> None:  # noqa: N802 (Qt naming)
        from PySide6.QtWidgets import QApplication
        app = QApplication.instance()
        force = bool(app.property("forceQuit"))
        if not force and self.config.close_behavior == "minimize":
            event.ignore()
            self.hide()
            return
        event.accept()
