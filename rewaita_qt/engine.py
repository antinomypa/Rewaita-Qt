# engine.py
#
# SPDX-License-Identifier: GPL-3.0-or-later

"""GTK4/GTK3 theme generation.

This is a port of the desktop independent parts of the original Rewaita
engine. GNOME Shell, Cinnamon, Firefox and custom theme editing were removed.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path

from .colors import hex_to_rgb, resolve_color
from .paths import (
    BACKUP_DIR,
    GTK3_CONFIG_DIR,
    GTK4_CONFIG_DIR,
    GTKSOURCEVIEW_DIR,
    TEMPLATE_DIR,
    THEME_ASSETS,
    THEMES_DIR,
)
from .themes import parse_css_colors

# ---------------------------------------------------------------------------
# Extra option stylesheets (kept from the original project)
# ---------------------------------------------------------------------------

transparency_css = """
.background {
	opacity: 0.92;
}
"""

border_css = """
window {
  border: none;
}

window.csd.maximized, window.csd.fullscreen, window.csd.tiled,
window.csd.tiled-top, window.csd.tiled-right, window.csd.tiled-bottom,
window.csd.tiled-left {
  border-radius: 0;
  border: none;
  transition: none;
}

window.csd:backdrop {
  transition: box-shadow 75ms cubic-bezier(0, 0, 0.2, 1);
  box-shadow: 0 8px 6px -5px rgba(0,0,0,0.2), 0 16px 15px 2px rgba(0,0,0,0.14),
              0 6px 18px 5px rgba(0,0,0,0.12), 0 0 0 2px var(--accent-bg-color),
              0 0 36px transparent;
}

window.csd, window.solid-csd, popover contents, dialog .background {
  transition: none;
  box-shadow: 0 8px 6px -5px rgba(0,0,0,0.2), 0 16px 15px 2px rgba(0,0,0,0.14),
              0 6px 18px 5px rgba(0,0,0,0.12), 0 0 0 2px var(--accent-bg-color),
              0 0 36px transparent;
}
"""

sharp_corners_css = """
* {
   border-radius: 0px;
}
"""

accent_tab_css_gtk4 = """
*:selected {
    color: var(--accent-bg-color);
}

*:checked:not(expander) {
    color: var(--accent-fg-color);
    background-color: var(--accent-bg-color);
}
"""

window_blur = """
window { opacity: 0.76; backdrop-filter: blur(12px); }

.shortcuts,
popover > contents,
popover > arrow,
sheet {
  background-color: color-mix(in srgb, var(--window-bg-color) 55%, transparent);
  backdrop-filter: blur(12px);
}

sheet > * {
	opacity: 0.72;
}
"""

dialog_blur = """
.shortcuts,
popover > contents,
popover > arrow,
sheet {
  background-color: color-mix(in srgb, var(--window-bg-color) 50%, transparent);
  backdrop-filter: blur(12px);
}

sheet > * {
	opacity: 0.72;
}
"""

ACCENT_MAP = {
    "'blue'": "blue-1",
    "'teal'": "blue-2",
    "'green'": "green-1",
    "'yellow'": "yellow-1",
    "'orange'": "orange-1",
    "'red'": "red-1",
    "'pink'": "purple-1",
    "'purple'": "purple-2",
    "'slate'": "dark-1",
}

BLUR_CSS = {1: window_blur, 2: dialog_blur}


@dataclass
class ApplyResult:
    name: str
    hot_reloaded: bool = False
    hot_reload_message: str = ""


def theme_type_for_scheme(scheme: int) -> str:
    """XDG color-scheme: 0 = no preference, 1 = dark, 2 = light."""
    return "dark" if int(scheme) == 1 else "light"


def build_extra_css(prefs) -> str:
    parts: list[str] = []
    if prefs.get("transparency"):
        parts.append(transparency_css)
    if prefs.get("window"):
        parts.append(border_css)
    if prefs.get("sharp"):
        parts.append(sharp_corners_css)
    if prefs.get("accent-tabs"):
        parts.append(accent_tab_css_gtk4)

    try:
        blur = int(prefs.get("blur") or 0)
    except (TypeError, ValueError):
        blur = 0
    if blur in BLUR_CSS:
        parts.append(BLUR_CSS[blur])

    return "".join(parts)


def get_accent_color(colors: dict, prefs, theme_type: str) -> tuple[str, str]:
    accent_choice = int(prefs.get("accent-fg") or 0)
    dark = theme_type == "dark"

    if (
        accent_choice == 3
        or (dark and accent_choice == 1)
        or (not dark and accent_choice == 2)
    ):
        accent_fg = "#EEEEEE"
    else:
        accent_fg = "#222222"

    accent = str(prefs.get("accent") or "'blue'")
    palette_key = ACCENT_MAP.get(accent)
    if palette_key and palette_key in colors:
        return colors[palette_key], accent_fg

    if palette_key:
        return resolve_color(colors, palette_key), accent_fg

    # Fall back to a raw CSS variable, matching the original behavior.
    raw = accent.strip("'").strip('"')
    return f"var(--{raw})", accent_fg


def _backup_path(main_file: Path) -> Path | None:
    folder = main_file.parent.name
    if folder not in ("gtk-3.0", "gtk-4.0"):
        return None
    return BACKUP_DIR / folder / "gtk.css"


def _backup_main_file(main_file: Path) -> None:
    """Keep the first non-Rewaita gtk.css so Reset can restore it.

    On Plasma, ~/.config/gtk-4.0/gtk.css is often written by KDE's GTK
    settings module or another theme tool. Overwriting it blindly would lose
    that configuration, so the original is saved once.
    """
    backup = _backup_path(main_file)
    if backup is None or backup.exists() or not main_file.exists():
        return
    try:
        original = main_file.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return
    # Never back up a file that Rewaita itself generated.
    if "rewaita.css" in original:
        return
    backup.parent.mkdir(parents=True, exist_ok=True)
    backup.write_text(original, encoding="utf-8")


def create_companion_file(main_file: Path, companion_content: str) -> None:
    """Write the generated CSS and leave a persistent user override file."""
    directory = main_file.parent
    base, ext = os.path.splitext(str(main_file))
    persistent_file = Path(f"{base}-persistant{ext}")
    generated_file = directory / "rewaita.css"

    directory.mkdir(parents=True, exist_ok=True)
    _backup_main_file(main_file)

    if not persistent_file.exists():
        persistent_file.write_text(
            "/* Your persistent customizations go here.\n"
            "This file is imported by the generated stylesheet and is never overwritten. */\n",
            encoding="utf-8",
        )

    generated_file.write_text(companion_content.rstrip() + "\n", encoding="utf-8")
    main_file.write_text(
        f'@import url("{generated_file.name}");\n'
        f'@import url("{persistent_file.name}");\n',
        encoding="utf-8",
    )


def clear_gtk_theme(folder: str) -> None:
    file_path = GTK3_CONFIG_DIR if folder == "gtk-3.0" else GTK4_CONFIG_DIR
    file_path.mkdir(parents=True, exist_ok=True)
    main_file = file_path / "gtk.css"
    backup = _backup_path(main_file)

    # Restore whatever the user had before Rewaita touched this file.
    if backup is not None and backup.exists():
        shutil.copyfile(backup, main_file)
        return

    # With no backup, do not destroy an externally managed gtk.css.
    if main_file.exists():
        try:
            current = main_file.read_text(encoding="utf-8", errors="replace")
        except OSError:
            current = ""
        if "rewaita.css" not in current:
            return

    main_file.write_text(
        '@import url("gtk-persistant.css");\n', encoding="utf-8"
    )


def _window_control_css(control: str, gtk_version: str) -> str:
    if not control or control == "default":
        return ""
    path = THEME_ASSETS / "window-controls" / gtk_version / f"{control}.css"
    try:
        return path.read_text(encoding="utf-8")
    except OSError:
        return ""


def _write_breeze_icons() -> None:
    GTK4_CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    (GTK4_CONFIG_DIR / "minimize-symbolic.svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" '
        'viewBox="0 0 16 16"> <path fill="#bebebe" '
        'd="M2.8 6.4 3.9 5.3 8 9.4 12.1 5.3 13.2 6.4 8 11.6z"/></svg>',
        encoding="utf-8",
    )
    (GTK4_CONFIG_DIR / "maximize-symbolic.svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" '
        'viewBox="0 0 16 16"> <path fill="#bebebe" '
        'd="M2.8 9.6 3.9 10.7 8 6.6 12.1 10.7 13.2 9.6 8 4.4z"/></svg>',
        encoding="utf-8",
    )


def _write_gtk4_theme(theme_css: str, extras: str, prefs) -> None:
    GTK4_CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    create_companion_file(GTK4_CONFIG_DIR / "gtk.css", theme_css + extras)

    if prefs.get("window-controls") == "breeze":
        _write_breeze_icons()


def _write_gedit_scheme(colors: dict) -> None:
    """GtkSourceView 5 is used by gedit / GNOME Text Editor, both GTK4 apps."""
    template_path = TEMPLATE_DIR / "gedit-template.xml"
    try:
        template = template_path.read_text(encoding="utf-8")
    except OSError:
        return

    defaults = {
        "accent-fg-color": "#eeeeee",
        "accent-color": "#3584e4",
        "window-fg-color": "#ffffff",
        "window-bg-color": "#202020",
        "card-bg-color": "#303030",
        "headerbar-bg-color": "#282828",
        "yellow-1": "#c88800",
        "orange-1": "#ed5b00",
        "red-1": "#e62d42",
        "purple-1": "#d56199",
        "purple-2": "#9141ac",
        "blue-1": "#3584e4",
        "blue-2": "#2190a4",
        "green-1": "#3a944a",
        "light-1": "#ffffff",
    }
    values = {key: resolve_color(colors, key, default) for key, default in defaults.items()}

    try:
        content = template.format(**values)
        GTKSOURCEVIEW_DIR.mkdir(parents=True, exist_ok=True)
        (GTKSOURCEVIEW_DIR / "rewaita.xml").write_text(content, encoding="utf-8")
    except (KeyError, ValueError, OSError):
        # A style scheme is a nice-to-have; never fail theme generation for it.
        pass


def parse_gtk_theme(colors: dict, prefs, window_control: str = "default") -> None:
    """Generate the GTK3 stylesheet and the GtkSourceView color scheme."""
    colors = dict(colors)

    colors.setdefault("accent-color", resolve_color(colors, "accent-color", "#3584e4"))
    colors.setdefault(
        "accent-fg-color", resolve_color(colors, "accent-fg-color", "#eeeeee")
    )

    if prefs.get("window"):
        colors["border-color"] = colors.get("accent-color", "#3584e4")
    else:
        colors["border-color"] = "transparent"
    colors.setdefault("borders-color", colors["border-color"])

    if prefs.get("transparency"):
        for key in ("window-bg-color", "headerbar-bg-color", "card-bg-color"):
            value = resolve_color(colors, key, "#000000")
            try:
                rgb = hex_to_rgb(value)
            except (ValueError, TypeError):
                continue
            colors[key] = f"rgba({rgb[0]}, {rgb[1]}, {rgb[2]}, 0.82)"

    try:
        card_rgb = hex_to_rgb(resolve_color(colors, "card-bg-color", "#000000"))
        fg_rgb = hex_to_rgb(resolve_color(colors, "window-fg-color", "#ffffff"))
        colors["headerbar-bg-color"] = (
            f"rgba({(card_rgb[0] + fg_rgb[0]) // 2}, "
            f"{(card_rgb[1] + fg_rgb[1]) // 2}, "
            f"{(card_rgb[2] + fg_rgb[2]) // 2}, 0.2)"
        )
    except (ValueError, TypeError):
        pass

    _write_gedit_scheme(colors)

    if not prefs.get("modify-gtk3-theme"):
        # Make sure a previously generated GTK3 theme stops being applied.
        clear_gtk_theme("gtk-3.0")
        return

    try:
        gtk3_css = (TEMPLATE_DIR / "gtk3-template.css").read_text(encoding="utf-8")
    except OSError:
        return

    # Replace the longest names first so e.g. @accent-color does not eat a
    # theoretically longer key.
    for key in sorted(colors, key=len, reverse=True):
        gtk3_css = gtk3_css.replace(f"@{key}", str(colors[key]))

    if window_control != "default":
        gtk3_css += _window_control_css(window_control, "gtk3")

    if prefs.get("sharp"):
        gtk3_css += "\n\n* {border-radius: 0px;}\n\n"

    GTK3_CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    create_companion_file(GTK3_CONFIG_DIR / "gtk.css", gtk3_css)


def hot_reload() -> tuple[bool, str]:
    """Ask running GTK apps to reload their CSS.

    The original app toggles the GNOME high-contrast accessibility key. This
    still just emits a setting change, so it is kept for experimentation on
    Plasma (it needs gsettings-desktop-schemas and may do nothing at all).
    Inside the Flatpak the bundled dconf GIO module talks to the host dconf
    service through ca.desrt.dconf, so the same key reaches host GTK apps.
    """
    gsettings = shutil.which("gsettings")
    if not gsettings:
        return False, "gsettings not found; restart GTK apps manually"

    try:
        check = subprocess.run(
            [
                gsettings,
                "get",
                "org.gnome.desktop.a11y.interface",
                "high-contrast",
            ],
            capture_output=True,
            text=True,
            timeout=3,
        )
        if check.returncode != 0:
            return False, "GNOME a11y schema unavailable; restart GTK apps manually"

        # Toggle to the opposite value and back so an existing high-contrast
        # preference is preserved.
        current = check.stdout.strip().lower()
        first, second = ("false", "true") if current == "true" else ("true", "false")

        for value in (first, second):
            result = subprocess.run(
                [
                    gsettings,
                    "set",
                    "org.gnome.desktop.a11y.interface",
                    "high-contrast",
                    value,
                ],
                capture_output=True,
                text=True,
                timeout=3,
            )
            time.sleep(0.05)
            if result.returncode != 0:
                detail = (result.stderr or result.stdout).strip()
                return False, f"gsettings failed: {detail or 'unknown error'}"
        return True, "GTK reload signal sent"
    except (OSError, subprocess.SubprocessError) as error:
        return False, f"Hot reload failed: {error}"


def apply_theme(theme_type: str, filename: str, prefs) -> ApplyResult:
    """Generate all GTK theme files for ``filename``."""
    theme_path = THEMES_DIR / theme_type / filename
    theme_css = theme_path.read_text(encoding="utf-8")

    colors = parse_css_colors(theme_css)
    accent_color, accent_fg = get_accent_color(colors, prefs, theme_type)
    colors["accent-color"] = accent_color
    colors["accent-fg-color"] = accent_fg

    extras = "\n" + _window_control_css(
        str(prefs.get("window-controls") or "default"), "gtk4"
    )
    extras += build_extra_css(prefs)
    extras += (
        f"\n@define-color accent_bg_color {accent_color};\n"
        f"@define-color accent_fg_color {accent_fg};\n"
    )

    _write_gtk4_theme(theme_css, extras, prefs)
    parse_gtk_theme(colors, prefs, str(prefs.get("window-controls") or "default"))

    result = ApplyResult(name=filename.removesuffix(".css"))
    if prefs.get("hot-reload", True):
        result.hot_reloaded, result.hot_reload_message = hot_reload()
    return result


def reset_to_default(prefs) -> ApplyResult:
    clear_gtk_theme("gtk-3.0")
    clear_gtk_theme("gtk-4.0")

    result = ApplyResult(name="Default")
    if prefs.get("hot-reload", True):
        result.hot_reloaded, result.hot_reload_message = hot_reload()
    return result
