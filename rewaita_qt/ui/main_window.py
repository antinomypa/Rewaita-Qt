# ui/main_window.py
#
# SPDX-License-Identifier: GPL-3.0-or-later

"""Main Rewaita Qt window."""

from __future__ import annotations

from PySide6.QtCore import QFileSystemWatcher, QTimer, Qt
from PySide6.QtGui import QAction, QIcon, QKeySequence
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QMenu,
    QScrollArea,
    QStatusBar,
    QSystemTrayIcon,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from .. import engine
from ..desktop import set_autostart
from ..paths import CONFIG_HOME, ICON_PATH, IS_FLATPAK
from ..qt_palette import apply_kde_palette
from ..themes import find_theme
from .custom_page import CustomPage
from .fine_tune_page import FineTunePage
from .theme_page import ThemePage


class MainWindow(QWidget):
    def __init__(self, prefs, watcher, parent=None):
        super().__init__(parent)
        self.prefs = prefs
        self.watcher = watcher
        self.scheme = watcher.current_scheme
        self._force_quit = False
        self._tray: QSystemTrayIcon | None = None
        self._tray_menu: QMenu | None = None
        self._hidden_notice_shown = False
        self._palette_watcher: QFileSystemWatcher | None = None

        self.setWindowTitle("Rewaita Qt")
        self.setWindowIcon(QIcon(str(ICON_PATH)))
        self.resize(1000, 820)
        self.setMinimumSize(860, 640)

        self._build_ui()
        self._build_tray()
        self._build_palette_watcher()

        self.watcher.changed.connect(self.on_scheme_changed)
        set_autostart(
            bool(self.prefs.get("autostart")),
            bool(self.prefs.get("run-in-background")),
        )

        # Another GTK configuration tool may have rewritten gtk.css while the
        # app was not running. Re-apply as soon as the event loop is ready.
        if (
            self.prefs.get("light-theme") != "default"
            or self.prefs.get("dark-theme") != "default"
        ):
            QTimer.singleShot(0, lambda: self.apply_current(announce=False))

    # ------------------------------------------------------------------
    # UI
    # ------------------------------------------------------------------

    def _build_ui(self) -> None:
        self.tabs = QTabWidget(self)

        self.theme_page = ThemePage(self.prefs, self)
        self.theme_page.theme_selected.connect(self.select_theme)
        self.theme_page.reset_requested.connect(self.reset_theme)
        self.theme_page.reapply_requested.connect(self.apply_current)
        self.theme_page.window_control_changed.connect(self.set_window_control)
        self.tabs.addTab(self._scroll(self.theme_page), "Theming")

        self.custom_page = CustomPage(self, self)
        self.tabs.addTab(self._scroll(self.custom_page), "Custom")

        self.fine_tune = FineTunePage(self.prefs, self)
        self.fine_tune.changed.connect(self.on_options_changed)
        self.fine_tune.background_toggled.connect(self.on_background_toggled)
        self.fine_tune.autostart_toggled.connect(self.on_autostart_toggled)
        self.fine_tune.reload_requested.connect(self.reload_now)
        self.tabs.addTab(self._scroll(self.fine_tune), "Fine Tune")

        central = QWidget(self)
        central_layout = QVBoxLayout(central)
        central_layout.setContentsMargins(10, 12, 10, 0)
        central_layout.setSpacing(0)
        central_layout.addSpacing(4)
        central_layout.addWidget(self.tabs)

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        root.addWidget(central, 1)
        self._status = QStatusBar(self)
        root.addWidget(self._status)

        self._status.showMessage("Ready", 3000)

        # No QMenuBar: Plasma exports it to the global menu, but the hidden
        # menu bar still paints a 1px border above the page that does not
        # follow runtime palette changes. Keep the actions as window
        # shortcuts instead; the tray menu provides the same commands.
        reload_action = QAction("Reload GTK Apps", self)
        reload_action.setShortcut(QKeySequence("Ctrl+R"))
        reload_action.triggered.connect(self.reload_now)
        self.addAction(reload_action)

        quit_action = QAction("Quit", self)
        quit_action.setShortcut(QKeySequence("Ctrl+Q"))
        quit_action.triggered.connect(self.quit_app)
        self.addAction(quit_action)

    def _scroll(self, widget: QWidget) -> QScrollArea:
        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setWidget(widget)
        return scroll

    def _build_tray(self) -> None:
        if not QSystemTrayIcon.isSystemTrayAvailable():
            return

        self._tray = QSystemTrayIcon(QIcon(str(ICON_PATH)), self)
        self._tray_menu = QMenu()

        show_action = self._tray_menu.addAction("Show Rewaita Qt")
        show_action.triggered.connect(self.show_normal)

        reload_action = self._tray_menu.addAction("Reload GTK Apps")
        reload_action.triggered.connect(self.reload_now)

        self._tray_menu.addSeparator()

        quit_action = self._tray_menu.addAction("Quit")
        quit_action.triggered.connect(self.quit_app)

        self._tray.setContextMenu(self._tray_menu)
        self._tray.setToolTip("Rewaita Qt")
        self._tray.activated.connect(self._on_tray_activated)
        self._tray.show()

    def _on_tray_activated(self, reason) -> None:
        if reason in (
            QSystemTrayIcon.ActivationReason.Trigger,
            QSystemTrayIcon.ActivationReason.DoubleClick,
        ):
            self.show_normal()

    def _build_palette_watcher(self) -> None:
        # In a Flatpak the Qt platform theme may not follow Plasma palette
        # changes, so watch the host kdeglobals file directly.
        if not IS_FLATPAK:
            return
        path = CONFIG_HOME / "kdeglobals"
        if not path.is_file():
            return
        self._palette_watcher = QFileSystemWatcher([str(path)], self)
        self._palette_watcher.fileChanged.connect(self._on_kdeglobals_changed)

    def _on_kdeglobals_changed(self, path: str) -> None:
        self.refresh_qt_palette()
        watcher = self._palette_watcher
        if watcher is not None and path not in watcher.files():
            # KDE often replaces the file atomically; put the watch back.
            watcher.addPath(path)

    @property
    def has_tray(self) -> bool:
        return self._tray is not None

    # ------------------------------------------------------------------
    # Theme application
    # ------------------------------------------------------------------

    @property
    def current_type(self) -> str:
        return engine.theme_type_for_scheme(self.scheme)

    def show_status(self, message: str) -> None:
        self._status.showMessage(message, 6000)

    def refresh_qt_palette(self) -> None:
        """Follow the host Plasma palette while running inside Flatpak."""
        if IS_FLATPAK and apply_kde_palette():
            self.theme_page.refresh_palette()
            self.fine_tune.update()

    def apply_current(self, announce: bool = True) -> bool:
        theme_type = self.current_type
        filename = str(self.prefs.get(f"{theme_type}-theme") or "default")

        try:
            if filename == "default":
                result = engine.reset_to_default(self.prefs)
                message = "Theme reset to default"
            else:
                result = engine.apply_theme(theme_type, filename, self.prefs)
                message = f"Active theme set to {result.name}"
        except Exception as error:  # noqa: BLE001 - surface any file error to the UI
            self.show_status(f"Failed to apply theme: {error}")
            return False

        if result.hot_reload_message and not result.hot_reloaded and self.prefs.get(
            "hot-reload", True
        ):
            message += " — " + result.hot_reload_message

        if announce:
            self.show_status(message)
        return True

    def select_theme(self, filename: str, theme_type: str) -> None:
        self.prefs.set(f"{theme_type}-theme", filename)
        self.theme_page.set_active(theme_type, filename)

        name = "Default" if filename == "default" else filename.removesuffix(".css")
        if theme_type == self.current_type:
            self.apply_current()
        else:
            self.show_status(
                f"{theme_type.capitalize()} theme saved: {name} "
                f"(applies when {theme_type} mode is active)"
            )

    def reset_theme(self, theme_type: str) -> None:
        self.select_theme("default", theme_type)

    def set_window_control(self, value: str) -> None:
        self.prefs.set("window-controls", value)
        self.apply_current()

    def on_options_changed(self) -> None:
        self.apply_current()

    def on_background_toggled(self, enabled: bool) -> None:
        # Keep the autostart entry in sync with how the app should start.
        if self.prefs.get("autostart"):
            set_autostart(True, enabled)

        if enabled:
            message = "Run in background enabled"
        else:
            message = "Run in background disabled"
        if self.prefs.get("autostart"):
            message += "; autostart entry updated"
        self.show_status(message)

    def on_autostart_toggled(self, enabled: bool) -> None:
        set_autostart(enabled, bool(self.prefs.get("run-in-background")))
        self.show_status(
            "Start at login enabled"
            if enabled
            else "Start at login disabled"
        )

    def on_scheme_changed(self, scheme: int) -> None:
        self.scheme = int(scheme)
        self.refresh_qt_palette()
        # Plasma may write kdeglobals a moment after the portal signal.
        QTimer.singleShot(800, self.refresh_qt_palette)
        mode = "dark" if self.scheme == 1 else "light"
        self.show_status(f"Desktop switched to {mode} mode; applying {mode} theme")
        self.apply_current(announce=False)

    def reload_now(self, *_args) -> None:
        _ok, message = engine.hot_reload()
        self.show_status(message)

    def apply_cli_theme(self, name: str) -> bool:
        theme_type = self.current_type
        theme = find_theme(name, theme_type)
        if theme is None:
            self.show_status(f"Theme not found for {theme_type} mode: {name}")
            return False
        self.select_theme(theme.filename, theme.theme_type)
        self.show_status(f"Active theme set to {theme.name}")
        return True

    # ------------------------------------------------------------------
    # Window / tray lifecycle
    # ------------------------------------------------------------------

    def show_normal(self, *_args) -> None:
        self.show()
        self.setWindowState(
            (self.windowState() & ~Qt.WindowState.WindowMinimized)
            | Qt.WindowState.WindowActive
        )
        self.raise_()
        self.activateWindow()

    def quit_app(self, *_args) -> None:
        self._force_quit = True
        QApplication.quit()

    def closeEvent(self, event) -> None:
        can_hide = bool(self.prefs.get("run-in-background")) and self.has_tray
        if self._force_quit or not can_hide:
            self._force_quit = True
            event.accept()
            QApplication.quit()
            return

        event.ignore()
        self.hide()
        if not self._hidden_notice_shown and self._tray is not None:
            self._hidden_notice_shown = True
            self._tray.showMessage(
                "Rewaita Qt",
                "Still running in the background to follow the desktop "
                "light/dark setting.",
                QSystemTrayIcon.MessageIcon.Information,
                3000,
            )
