# themes.py
#
# SPDX-License-Identifier: GPL-3.0-or-later

"""Discovery of the bundled and user supplied GTK theme files."""

from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from pathlib import Path

from .colors import resolve_color
from .paths import THEME_ASSETS, THEMES_DIR

COLOR_RE = re.compile(
    r"--([a-z0-9-]+)\s*:\s*(#[a-fA-F0-9]+|[a-z0-9_-]+(?:\([^)]*\))?)\s*;",
    re.MULTILINE,
)

EMOJI_RE = re.compile(
    r"[\s\u200d\ufe0f]*[\U00010000-\U0010FFFF\u2600-\u2B55]+[\s\u200d\ufe0f]*",
    flags=re.UNICODE,
)

SWATCH_KEYS = [
    "red-1",
    "orange-1",
    "yellow-1",
    "green-1",
    "blue-1",
    "dark-1",
    "light-1",
]


@dataclass
class ThemeInfo:
    filename: str
    theme_type: str
    path: Path
    bundled: bool = False
    colors: dict = field(default_factory=dict)

    @property
    def name(self) -> str:
        return self.filename.removesuffix(".css")


def parse_css_colors(text: str) -> dict[str, str]:
    """Extract ``--variable: value;`` pairs from a theme file."""
    colors: dict[str, str] = {}
    for match in COLOR_RE.finditer(text):
        name, value = match.groups()
        if value.startswith("var("):
            continue
        colors[name] = value.strip()
    return colors


def resolved_colors(colors: dict) -> dict[str, str]:
    return {key: resolve_color(colors, key) for key in colors}


def adjust_theme_name(theme_name: str) -> str:
    """CLI friendly name: no emoji, spaces to dashes, lowercase."""
    name = EMOJI_RE.sub("", theme_name)
    return name.replace(" ", "-").replace(".css", "").lower()


def _is_our_symlink(path: Path) -> bool:
    if not path.is_symlink():
        return False
    try:
        target = path.resolve()
    except OSError:
        return False
    try:
        target.relative_to(THEME_ASSETS.resolve())
        return True
    except ValueError:
        return False


def sync_bundled_themes() -> None:
    """Symlink the packaged themes into the writable user data directory.

    The original app did the same. It lets the UI treat bundled themes as
    read-only while keeping user themes in a normal location.
    """
    THEMES_DIR.mkdir(parents=True, exist_ok=True)

    for theme_type in ("light", "dark"):
        source_dir = THEME_ASSETS / theme_type
        target_dir = THEMES_DIR / theme_type
        target_dir.mkdir(parents=True, exist_ok=True)
        if not source_dir.is_dir():
            continue

        for source in source_dir.glob("*.css"):
            target = target_dir / source.name
            if target.exists() and not target.is_symlink():
                # A real user file wins; never overwrite it.
                continue
            if target.is_symlink():
                if _is_our_symlink(target) or not target.exists():
                    target.unlink()
                else:
                    # Somebody else's symlink; leave it alone.
                    continue
            try:
                os.symlink(source, target)
            except OSError:
                pass


def list_themes(theme_type: str) -> list[ThemeInfo]:
    theme_dir = THEMES_DIR / theme_type
    if not theme_dir.is_dir():
        return []

    themes: list[ThemeInfo] = []
    for path in theme_dir.iterdir():
        if not path.is_file() or path.suffix.lower() != ".css":
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            text = ""
        bundled = _is_our_symlink(path)
        themes.append(
            ThemeInfo(
                filename=path.name,
                theme_type=theme_type,
                path=path,
                bundled=bundled,
                colors=parse_css_colors(text),
            )
        )

    themes.sort(key=lambda item: item.name.casefold())
    return themes


def find_theme(name: str, theme_type: str) -> ThemeInfo | None:
    name = (name or "").strip()
    if not name:
        return None

    themes = list_themes(theme_type)
    # Accept an exact filename, a display name, or the CLI adjusted name.
    for theme in themes:
        if theme.filename == name or theme.name == name:
            return theme
    target = adjust_theme_name(name)
    for theme in themes:
        if adjust_theme_name(theme.filename) == target:
            return theme
    return None


def available_names(theme_type: str) -> list[str]:
    return sorted(adjust_theme_name(theme.filename) for theme in list_themes(theme_type))
