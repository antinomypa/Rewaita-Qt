# colors.py
#
# SPDX-License-Identifier: GPL-3.0-or-later

"""Color helpers shared by the engine and the theme preview cards."""

from __future__ import annotations

import re

from PySide6.QtGui import QColor

_RGB_RE = re.compile(r"^rgba?\(([^)]*)\)$", re.IGNORECASE)


def hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    if hex_color.startswith("rgba") or hex_color.startswith("rgb"):
        parts = re.findall(r"[\d.]+", hex_color)
        return tuple(int(float(p)) for p in parts[:3])  # type: ignore[return-value]

    value = hex_color.lstrip("#")
    if len(value) == 3:
        value = "".join(c * 2 for c in value)
    return tuple(int(value[i : i + 2], 16) for i in (0, 2, 4))


def rgb_to_hex(rgb) -> str:
    r, g, b = (int(round(max(0, min(255, c)))) for c in rgb)
    return f"#{r:02x}{g:02x}{b:02x}"


def resolve_color(colors: dict, key: str, default: str = "#808080") -> str:
    """Resolve ``var(--x)`` / ``@x`` aliases against a color dictionary."""
    seen: set[str] = set()
    for _ in range(8):
        if key in seen:
            break
        seen.add(key)
        value = colors.get(key)
        if not value:
            return default
        value = str(value).strip()
        if value.startswith("var(--") and value.endswith(")"):
            key = value[6:-1].strip()
            continue
        if value.startswith("@"):
            key = value[1:].strip()
            continue
        return value
    return default


def is_color_like(value: str | None) -> bool:
    if not value:
        return False
    value = str(value).strip()
    if value.startswith("#") or _RGB_RE.match(value):
        return True
    return QColor(value).isValid()


def qcolor_from_css(value: str | None, default: str = "#808080") -> QColor:
    """Convert the CSS colors found in the theme files to a QColor."""
    if not value:
        return QColor(default)

    value = str(value).strip()
    match = _RGB_RE.match(value)
    if match:
        body = match.group(1).replace("/", ",")
        parts = [p.strip() for p in body.split(",") if p.strip()]
        try:
            numbers = [float(p.rstrip("%")) for p in parts[:4]]
            # Percent values are unusual in these theme files; only handle
            # the common 0-255 form and a 0-1 alpha channel.
            if len(numbers) >= 3:
                alpha = 255
                if len(numbers) == 4:
                    alpha = int(max(0.0, min(1.0, numbers[3])) * 255)
                color = QColor(
                    max(0, min(255, int(numbers[0]))),
                    max(0, min(255, int(numbers[1]))),
                    max(0, min(255, int(numbers[2]))),
                    alpha,
                )
                if color.isValid():
                    return color
        except ValueError:
            pass

    color = QColor(value)
    if color.isValid():
        return color
    return QColor(default)
