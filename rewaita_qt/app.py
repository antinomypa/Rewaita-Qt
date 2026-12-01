# app.py
#
# SPDX-License-Identifier: GPL-3.0-or-later

"""Application entry point and a very small single-instance guard."""

from __future__ import annotations

import json
import os
import sys

from PySide6.QtCore import QIODevice, QObject
from PySide6.QtGui import QGuiApplication, QIcon
from PySide6.QtNetwork import QLocalServer, QLocalSocket
from PySide6.QtWidgets import QApplication

from . import __version__, engine
from .desktop import ColorSchemeWatcher
from .paths import ICON_PATH, IS_FLATPAK
from .preferences import Preferences
from .qt_palette import apply_kde_palette
from .themes import available_names, find_theme, sync_bundled_themes
from .ui.main_window import MainWindow

USAGE = """\
Rewaita Qt - change the look of GTK4 apps on Plasma

Usage:
  rewaita-qt                 Open the window
  rewaita-qt --background    Stay hidden and follow the light/dark setting
  rewaita-qt --theme=NAME    Apply a theme and exit
  rewaita-qt --list          List available themes for the current mode
  rewaita-qt --help          Show this help

Theme names are lower case, spaces become dashes and emoji are removed,
for example "Dracula 🧛" -> dracula.
"""


def parse_args(argv: list[str]) -> dict:
    result = {
        "background": False,
        "theme": None,
        "list": False,
        "help": False,
        "version": False,
    }

    index = 0
    while index < len(argv):
        argument = argv[index]
        if argument in ("-b", "--background"):
            result["background"] = True
        elif argument in ("-l", "--list"):
            result["list"] = True
        elif argument in ("-h", "--help"):
            result["help"] = True
        elif argument == "--version":
            result["version"] = True
        elif argument.startswith("--theme="):
            result["theme"] = argument.split("=", 1)[1]
        elif argument in ("-t", "--theme"):
            index += 1
            if index < len(argv):
                result["theme"] = argv[index]
        index += 1

    return result


class SingleInstance(QObject):
    """Forward a second launch to the already running instance."""

    def __init__(self, handler, parent=None):
        super().__init__(parent)
        self.name = f"rewaita-qt-{os.getuid()}"
        self._handler = handler
        self._server: QLocalServer | None = None
        self._buffers: dict[QLocalSocket, bytes] = {}

    def send(self, args: list[str]) -> bool:
        socket = QLocalSocket()
        socket.connectToServer(self.name, QIODevice.OpenModeFlag.WriteOnly)
        if not socket.waitForConnected(300):
            return False
        socket.write(json.dumps(args).encode("utf-8") + b"\n")
        socket.flush()
        socket.waitForBytesWritten(1000)
        socket.disconnectFromServer()
        return True

    def listen(self) -> bool:
        QLocalServer.removeServer(self.name)
        self._server = QLocalServer(self)
        self._server.newConnection.connect(self._on_new_connection)
        return self._server.listen(self.name)

    def _on_new_connection(self) -> None:
        if self._server is None:
            return
        socket = self._server.nextPendingConnection()
        if socket is None:
            return
        self._buffers[socket] = b""
        socket.readyRead.connect(lambda s=socket: self._read(s))
        socket.disconnected.connect(lambda s=socket: self._cleanup(s))

    def _read(self, socket: QLocalSocket) -> None:
        self._buffers[socket] = self._buffers.get(socket, b"") + bytes(
            socket.readAll()
        )
        while b"\n" in self._buffers[socket]:
            line, self._buffers[socket] = self._buffers[socket].split(b"\n", 1)
            if not line.strip():
                continue
            try:
                args = json.loads(line.decode("utf-8"))
            except (ValueError, UnicodeDecodeError):
                continue
            if isinstance(args, list):
                self._handler(args)

    def _cleanup(self, socket: QLocalSocket) -> None:
        self._buffers.pop(socket, None)
        socket.deleteLater()


def print_themes(scheme: int) -> None:
    theme_type = engine.theme_type_for_scheme(scheme)
    print(f"Available {theme_type} themes:")
    for name in available_names(theme_type):
        print(f"  {name}")


def apply_theme_direct(prefs: Preferences, scheme: int, name: str) -> int:
    theme_type = engine.theme_type_for_scheme(scheme)
    theme = find_theme(name, theme_type)
    if theme is None:
        print(f"Theme not found for {theme_type} mode: {name}")
        print("Use --list to see the available names.")
        return 1

    prefs.set(f"{theme_type}-theme", theme.filename)
    engine.apply_theme(theme_type, theme.filename, prefs)
    print(f"Applied {theme.name} ({theme_type})")
    return 0


def handle_remote(args: list[str], state: dict) -> None:
    window = state.get("window")
    if window is None:
        return
    parsed = parse_args(args)
    if parsed["theme"]:
        window.apply_cli_theme(parsed["theme"])
    if parsed["background"]:
        window.hide()
    elif not parsed["theme"]:
        window.show_normal()


def main(argv: list[str] | None = None) -> int:
    arguments = list(sys.argv[1:] if argv is None else argv)
    options = parse_args(arguments)

    if options["help"]:
        print(USAGE, end="")
        return 0
    if options["version"]:
        print(f"Rewaita Qt {__version__}")
        return 0

    app = QApplication(sys.argv[:1])
    app.setApplicationName("Rewaita Qt")
    app.setApplicationVersion(__version__)
    app.setOrganizationName("SwordPuffin")
    app.setQuitOnLastWindowClosed(False)
    app.setWindowIcon(QIcon(str(ICON_PATH)))
    QGuiApplication.setDesktopFileName("io.github.swordpuffin.rewaita-qt")

    # Inside Flatpak the Qt platform theme does not always pick up Plasma
    # palette changes. Use the host kdeglobals file so the app (and the line
    # between the decoration and the page) follows the current color scheme.
    if IS_FLATPAK:
        apply_kde_palette()

    prefs = Preferences()
    sync_bundled_themes()
    watcher = ColorSchemeWatcher()

    if options["list"]:
        print_themes(watcher.current_scheme)
        return 0

    state: dict = {"window": None}
    instance = SingleInstance(lambda args: handle_remote(args, state))
    if instance.send(arguments):
        if options["theme"]:
            print("Sent to the running Rewaita Qt instance.")
        return 0

    # One-shot CLI theme apply does not need a window.
    if options["theme"]:
        return apply_theme_direct(prefs, watcher.current_scheme, options["theme"])

    window = MainWindow(prefs, watcher)
    state["window"] = window
    instance.listen()

    if options["background"] and window.has_tray:
        window.hide()
    else:
        window.show()

    return app.exec()
