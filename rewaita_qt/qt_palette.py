# qt_palette.py
#
# SPDX-License-Identifier: GPL-3.0-or-later

"""Make the Qt palette follow Plasma color changes inside Flatpak.

Qt's platform theme normally updates the palette when Plasma changes colors.
Inside a Flatpak that does not always happen, so the host ``kdeglobals`` file
is read (the BaseApp grants read access to it) and applied to QApplication.
"""

from __future__ import annotations

import configparser
from pathlib import Path

from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication

from .paths import CONFIG_HOME

KDEGLOBALS = CONFIG_HOME / "kdeglobals"


def _parse_color(raw: str | None, fallback: QColor) -> QColor:
    if not raw:
        return fallback

    raw = raw.strip()
    if raw.startswith("#"):
        color = QColor(raw)
        return color if color.isValid() else fallback

    parts = [part.strip() for part in raw.split(",")]
    if len(parts) >= 3:
        try:
            color = QColor(int(parts[0]), int(parts[1]), int(parts[2]))
            if color.isValid():
                return color
        except ValueError:
            pass
    return fallback


def _get(
    parser: configparser.ConfigParser,
    section: str,
    key: str,
    fallback: QColor,
) -> QColor:
    try:
        value = parser.get(section, key, fallback=None)
    except (configparser.Error, KeyError):
        value = None
    return _parse_color(value, fallback)


def palette_from_kdeglobals(path: Path | None = None) -> QPalette | None:
    path = Path(path) if path else KDEGLOBALS
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None

    parser = configparser.ConfigParser(interpolation=None, strict=False)
    try:
        parser.read_string(text)
    except configparser.Error:
        return None

    if not parser.has_section("Colors:Window"):
        return None

    fallback = QColor("#eff0f1")
    window = _get(parser, "Colors:Window", "BackgroundNormal", fallback)
    window_text = _get(
        parser, "Colors:Window", "ForegroundNormal", QColor("#232629")
    )
    view = _get(parser, "Colors:View", "BackgroundNormal", window)
    view_text = _get(
        parser, "Colors:View", "ForegroundNormal", window_text
    )
    view_alt = _get(parser, "Colors:View", "BackgroundAlternate", view)
    button = _get(parser, "Colors:Button", "BackgroundNormal", window)
    button_text = _get(
        parser, "Colors:Button", "ForegroundNormal", window_text
    )
    selection = _get(
        parser, "Colors:Selection", "BackgroundNormal", QColor("#1d99f3")
    )
    selection_text = _get(
        parser, "Colors:Selection", "ForegroundNormal", QColor("#ffffff")
    )
    tooltip_bg = _get(parser, "Colors:Tooltip", "BackgroundNormal", window)
    tooltip_text = _get(
        parser, "Colors:Tooltip", "ForegroundNormal", window_text
    )
    inactive = _get(
        parser, "Colors:Window", "ForegroundInactive", QColor("#7a7f8c")
    )
    link = _get(parser, "Colors:Window", "ForegroundLink", selection)
    visited = _get(parser, "Colors:Window", "ForegroundVisited", link)

    palette = QPalette()
    # setColor(role, color) sets all color groups; disabled foregrounds are
    # overridden below.
    palette.setColor(QPalette.ColorRole.Window, window)
    palette.setColor(QPalette.ColorRole.WindowText, window_text)
    palette.setColor(QPalette.ColorRole.Base, view)
    palette.setColor(QPalette.ColorRole.AlternateBase, view_alt)
    palette.setColor(QPalette.ColorRole.ToolTipBase, tooltip_bg)
    palette.setColor(QPalette.ColorRole.ToolTipText, tooltip_text)
    palette.setColor(QPalette.ColorRole.Text, view_text)
    palette.setColor(QPalette.ColorRole.Button, button)
    palette.setColor(QPalette.ColorRole.ButtonText, button_text)
    palette.setColor(QPalette.ColorRole.Highlight, selection)
    palette.setColor(QPalette.ColorRole.HighlightedText, selection_text)
    palette.setColor(QPalette.ColorRole.Link, link)
    palette.setColor(QPalette.ColorRole.LinkVisited, visited)
    palette.setColor(QPalette.ColorRole.PlaceholderText, inactive)

    # Breeze (and the tab-widget separator) use these derived roles.
    palette.setColor(QPalette.ColorRole.Light, button.lighter(150))
    palette.setColor(QPalette.ColorRole.Midlight, button.lighter(125))
    palette.setColor(QPalette.ColorRole.Mid, button.darker(130))
    palette.setColor(QPalette.ColorRole.Dark, button.darker(160))
    palette.setColor(QPalette.ColorRole.Shadow, button.darker(220))
    palette.setColor(
        QPalette.ColorRole.BrightText,
        QColor("#ffffff") if window.lightness() < 128 else window_text,
    )

    for group in (QPalette.ColorGroup.Inactive, QPalette.ColorGroup.Disabled):
        palette.setColor(group, QPalette.ColorRole.Highlight, selection)
        palette.setColor(group, QPalette.ColorRole.HighlightedText, selection_text)

    # Keep unfocused windows readable, but dim disabled text.
    palette.setColor(
        QPalette.ColorGroup.Inactive, QPalette.ColorRole.WindowText, window_text
    )
    palette.setColor(QPalette.ColorGroup.Inactive, QPalette.ColorRole.Text, view_text)
    palette.setColor(
        QPalette.ColorGroup.Inactive, QPalette.ColorRole.ButtonText, button_text
    )
    palette.setColor(
        QPalette.ColorGroup.Inactive, QPalette.ColorRole.PlaceholderText, inactive
    )
    for role in (
        QPalette.ColorRole.WindowText,
        QPalette.ColorRole.Text,
        QPalette.ColorRole.ButtonText,
        QPalette.ColorRole.PlaceholderText,
    ):
        palette.setColor(QPalette.ColorGroup.Disabled, role, inactive)

    return palette


def apply_kde_palette(path: Path | None = None) -> bool:
    palette = palette_from_kdeglobals(path)
    if palette is None:
        return False
    app = QApplication.instance()
    if app is None:
        return False
    app.setPalette(palette)
    return True
