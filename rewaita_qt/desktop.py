# desktop.py
#
# SPDX-License-Identifier: GPL-3.0-or-later

"""Plasma/XDG desktop integration.

The color scheme is read from the XDG desktop portal, with a settings.ini /
gsettings fallback. Portal signals are polled instead of connected so this
works the same with every portal implementation (and with older PySide6).
"""

from __future__ import annotations

import configparser
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

from PySide6.QtCore import QObject, QTimer, Signal
from PySide6.QtDBus import QDBus, QDBusConnection, QDBusMessage, QDBusVariant

from .paths import AUTOSTART_DIR, AUTOSTART_FILE, CONFIG_HOME

PORTAL_SERVICE = "org.freedesktop.portal.Desktop"
PORTAL_PATH = "/org/freedesktop/portal/desktop"
PORTAL_SETTINGS = "org.freedesktop.portal.Settings"


def _unwrap_variant(value):
    for _ in range(8):
        if isinstance(value, QDBusVariant):
            value = value.variant()
            continue
        if hasattr(value, "value") and not isinstance(
            value, (int, float, str, bool)
        ):
            try:
                inner = value.value
                value = inner() if callable(inner) else inner
                continue
            except Exception:
                break
        break
    return value


_portal_bus: QDBusConnection | None = None


def _session_bus() -> QDBusConnection:
    global _portal_bus
    if _portal_bus is None or not _portal_bus.isConnected():
        _portal_bus = QDBusConnection.sessionBus()
    return _portal_bus


def read_portal_color_scheme() -> int | None:
    """Read org.freedesktop.appearance / color-scheme from the portal."""
    try:
        bus = _session_bus()
        if not bus.isConnected():
            return None
        message = QDBusMessage.createMethodCall(
            PORTAL_SERVICE, PORTAL_PATH, PORTAL_SETTINGS, "Read"
        )
        message << "org.freedesktop.appearance" << "color-scheme"
        # A broken portal should not freeze the UI; 1.5s is plenty.
        reply = bus.call(message, QDBus.CallMode.Block, 1500)
        if reply.type() == QDBusMessage.MessageType.ErrorMessage:
            return None
        arguments = reply.arguments()
        if not arguments:
            return None
        value = int(_unwrap_variant(arguments[0]))
        return value if value in (0, 1, 2) else None
    except Exception:
        return None


def _read_gtk_settings_ini() -> int | None:
    for folder in ("gtk-4.0", "gtk-3.0"):
        path = CONFIG_HOME / folder / "settings.ini"
        if not path.is_file():
            continue
        parser = configparser.ConfigParser()
        try:
            parser.read(path, encoding="utf-8")
            value = parser.get(
                "Settings", "gtk-application-prefer-dark-theme", fallback=""
            )
        except (configparser.Error, OSError):
            continue
        if value.strip().lower() in ("1", "true", "yes"):
            return 1
        if value.strip():
            return 2
    return None


def _read_gsettings_color_scheme() -> int | None:
    gsettings = shutil.which("gsettings")
    if not gsettings:
        return None
    try:
        result = subprocess.run(
            [gsettings, "get", "org.gnome.desktop.interface", "color-scheme"],
            capture_output=True,
            text=True,
            timeout=3,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if result.returncode != 0:
        return None
    value = result.stdout.strip().strip("'\"")
    if value == "prefer-dark":
        return 1
    if value == "prefer-light":
        return 2
    return None


def read_color_scheme() -> int | None:
    value = read_portal_color_scheme()
    if value is not None:
        return value
    value = _read_gtk_settings_ini()
    if value is not None:
        return value
    return _read_gsettings_color_scheme()


class ColorSchemeWatcher(QObject):
    """Emit when the desktop switches between light and dark mode."""

    changed = Signal(int)

    def __init__(self, parent=None, interval_ms: int = 2000):
        super().__init__(parent)
        initial = read_color_scheme()
        self._scheme = initial if initial is not None else 0
        self._last_read = initial

        self._timer = QTimer(self)
        self._timer.setInterval(interval_ms)
        self._timer.timeout.connect(self.poll)
        self._timer.start()

    @property
    def current_scheme(self) -> int:
        return self._scheme

    def poll(self) -> None:
        value = read_color_scheme()
        if value is None:
            return
        self._last_read = value
        if value != self._scheme:
            self._scheme = value
            self.changed.emit(value)


def _is_flatpak() -> bool:
    return Path("/.flatpak-info").exists()


def _launch_command() -> str:
    if _is_flatpak():
        return "flatpak run io.github.swordpuffin.rewaita-qt"
    executable = shutil.which("rewaita-qt")
    if executable:
        return shlex.quote(executable)
    # Running straight from the source tree: run.sh sets up the cwd and then
    # starts `python -m rewaita_qt`, so it also works from the login session.
    source_run = Path(__file__).resolve().parent.parent / "run.sh"
    if source_run.is_file():
        return shlex.quote(str(source_run))
    return f"{shlex.quote(sys.executable)} -m rewaita_qt"


def is_autostart_enabled() -> bool:
    return AUTOSTART_FILE.is_file()


def set_autostart(enabled: bool, background: bool = True) -> None:
    if not enabled:
        try:
            AUTOSTART_FILE.unlink()
        except FileNotFoundError:
            pass
        return

    AUTOSTART_DIR.mkdir(parents=True, exist_ok=True)
    background_arg = " --background" if background else ""
    AUTOSTART_FILE.write_text(
        "[Desktop Entry]\n"
        "Type=Application\n"
        "Name=Rewaita Qt\n"
        "Comment=Keep GTK theme in sync with the desktop color scheme\n"
        f"Exec={_launch_command()}{background_arg}\n"
        "Icon=io.github.swordpuffin.rewaita-qt\n"
        "Terminal=false\n"
        "X-GNOME-Autostart-enabled=true\n",
        encoding="utf-8",
    )


def open_path(path) -> None:
    """Open a directory in the user's file manager."""
    from PySide6.QtCore import QUrl
    from PySide6.QtGui import QDesktopServices

    QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))
