# paths.py
#
# SPDX-License-Identifier: GPL-3.0-or-later

"""Filesystem locations used by Rewaita Qt.

Inside Flatpak, XDG_CONFIG_HOME/XDG_DATA_HOME are redirected into the app
sandbox. The GTK stylesheet, GtkSourceView scheme and autostart entry must
nevertheless be written to the *host* home directory (the manifest grants
access to those paths), while preferences and backups stay sandboxed.
"""

from __future__ import annotations

import os
from pathlib import Path

PACKAGE_DIR = Path(__file__).resolve().parent
DATA_DIR = PACKAGE_DIR / "data"
THEME_ASSETS = DATA_DIR / "themes"
TEMPLATE_DIR = DATA_DIR / "templates"
ICON_PATH = DATA_DIR / "icons" / "rewaita-qt.svg"

HOME = Path.home()
IS_FLATPAK = Path("/.flatpak-info").exists()

if IS_FLATPAK:
    CONFIG_HOME = HOME / ".config"
    HOST_DATA_HOME = HOME / ".local" / "share"
else:
    CONFIG_HOME = Path(os.environ.get("XDG_CONFIG_HOME") or HOME / ".config")
    HOST_DATA_HOME = Path(os.environ.get("XDG_DATA_HOME") or HOME / ".local" / "share")

# Application-private data: prefs, symlinked bundled themes and backups.
APP_DATA_HOME = Path(os.environ.get("XDG_DATA_HOME") or HOST_DATA_HOME)
APP_DATA_DIR = APP_DATA_HOME / "rewaita-qt"
THEMES_DIR = APP_DATA_DIR / "themes"
PREFS_FILE = APP_DATA_DIR / "prefs.json"
BACKUP_DIR = APP_DATA_DIR / "backup"

# Host integration paths.
GTK3_CONFIG_DIR = CONFIG_HOME / "gtk-3.0"
GTK4_CONFIG_DIR = CONFIG_HOME / "gtk-4.0"
GTKSOURCEVIEW_DIR = HOST_DATA_HOME / "gtksourceview-5" / "styles"
AUTOSTART_DIR = CONFIG_HOME / "autostart"
AUTOSTART_FILE = AUTOSTART_DIR / "rewaita-qt.desktop"
