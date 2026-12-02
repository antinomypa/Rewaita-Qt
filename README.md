# Rewaita Qt

<p align="center">
  <img src="rewaita_qt/data/icons/rewaita-qt.svg" width="128" height="128" alt="Rewaita Qt icon"/>
</p>

Rewaita Qt is a **Qt / KDE Plasma port** of the original [Rewaita](https://github.com/SwordPuffin/Rewaita) theme tool.

It generates GTK4 (and optional GTK3) stylesheets from the bundled Rewaita color themes, so **GTK applications running on Plasma** can use those themes while Plasma and other Qt applications keep their normal appearance.

> This project was written with **OpenCode + DeepSeek**.

---

## Origin

Rewaita Qt is a port of the original [Rewaita](https://github.com/SwordPuffin/Rewaita) project by Nathan Perlman.

The original is a Python + GTK4/libadwaita application designed primarily for GNOME. This port keeps the core theme-generation approach (parse a theme CSS file, resolve its color variables, write the generated GTK stylesheet) and rewrites the user interface in **PySide6** for KDE Plasma.

> This is an independent community port, not an official Rewaita release.

Original project:

- [https://github.com/SwordPuffin/Rewaita](https://github.com/SwordPuffin/Rewaita)
- [Rewaita wiki](https://github.com/SwordPuffin/Rewaita/wiki)

---

## Features

- Light and dark theme collections with color preview cards
- Built-in custom theme editor:
  - color pickers for main, success, destructive, warning, interface and named colors
  - extra CSS editor
  - create new themes or edit existing light/dark themes
- GTK4 theme generation:
  - `~/.config/gtk-4.0/gtk.css`
  - `~/.config/gtk-4.0/rewaita.css`
  - `~/.config/gtk-4.0/gtk-persistant.css`
- GtkSourceView 5 color scheme for gedit / GNOME Text Editor:
  - `~/.local/share/gtksourceview-5/styles/rewaita.xml`
- Optional GTK3 theme generation for GTK3 applications
- GTK4 window button presets with painted previews:
  - Default
  - Breeze
  - Colored
  - macOS
  - Mint
  - Hidden
- Manual accent color palette
- GTK4 extra options:
  - Transparency
  - Window borders
  - Sharp corners
  - Accent-colored selected tabs
  - Application blur
- Follows the desktop light/dark setting through the XDG Desktop Portal
- Responsive theme grid (the number of columns follows the window width)
- Run in background with a system tray icon
- Independent **Start at Login** option
- Single-instance behavior: launching the app again forwards the request to the running instance
- CLI: `--theme`, `--list`, `--background`
- Experimental hot reload support:
  - Source / pip install: toggles the GNOME accessibility setting via `gsettings`
  - Flatpak: uses a bundled dconf module and talks to the host dconf service through `ca.desrt.dconf`
- Flatpak manifest and build tooling
- Automatic backup of an existing `gtk.css`, restored by **Reset**
- In Flatpak, follows live Plasma palette changes without requiring a restart

---

## Differences from the original Rewaita

### Retained / ported

- Rewaita theme library and color-variable parsing
- GTK4 CSS generation and persistent user override file
- Optional GTK3 generation
- Built-in custom theme editor (color palette + extra CSS)
- Editing existing light and dark themes
- Window button styles
- Accent selection
- Transparency, borders, sharp corners, accent tabs and blur options
- CLI theme selection and listing
- Background operation and autostart
- Experimental hot reload mechanism

### Removed

| Feature | Status |
| --- | --- |
| GNOME Shell theme generation and extension restart | Removed |
| Cinnamon theme generation | Removed |
| Wallpaper tinting / generating a theme from an image | Removed |
| Firefox `userChrome.css` theme | Removed |
| GNOME top panel options: dark panel, transparent panel, no pills, light overview text | Removed |
| Theme delete action | Removed |
| In-app live preview of the GTK theme | Replaced by color preview cards |

The Qt application cannot apply GTK CSS to its own widgets, so the original "the app previews the selected GTK theme inside itself" behavior is intentionally replaced by the theme cards and their color swatches.

GNOME-specific accent integration is also replaced by a **manual accent palette**, which is the appropriate behavior on Plasma.

---

## Requirements

- KDE Plasma 6, or another desktop capable of running Qt6 applications
- Python 3.10+
- PySide6
- Optional: `gsettings-desktop-schemas` for the non-Flatpak hot reload experiment
- Optional: GTK3, only if you enable "Also Generate GTK-3.0 Theme"

Arch / Manjaro:

```bash
sudo pacman -S python-pyside6
# Optional, for hot reload outside Flatpak
sudo pacman -S gsettings-desktop-schemas
```

---

## Run from source

```bash
cd rewaita-qt
./run.sh
# or
python3 -m rewaita_qt
```

On first launch, the bundled themes are symlinked into the user data directory:

```text
~/.local/share/rewaita-qt/themes/light
~/.local/share/rewaita-qt/themes/dark
```

Preferences are stored at:

```text
~/.local/share/rewaita-qt/prefs.json
```

Generated GTK files:

```text
~/.config/gtk-4.0/gtk.css
~/.config/gtk-4.0/rewaita.css
~/.config/gtk-4.0/gtk-persistant.css
~/.config/gtk-3.0/...        # when GTK3 generation is enabled
~/.local/share/gtksourceview-5/styles/rewaita.xml
```

`gtk-persistant.css` is intended for your own overrides. It is imported by the generated stylesheet and is never overwritten.

Before the first theme is applied, an existing `gtk.css` that was not generated by Rewaita is backed up to:

```text
~/.local/share/rewaita-qt/backup/gtk-4.0/gtk.css
~/.local/share/rewaita-qt/backup/gtk-3.0/gtk.css
```

**Reset** restores that original file. If no backup exists, only the Rewaita `@import` is removed, so other tools' configuration is not destroyed.

---

## Install

```bash
cd rewaita-qt
python3 -m pip install --user .
```

Install the desktop file and icon (user-level):

```bash
install -Dm644 data/io.github.antinomypa.rewaita-qt.desktop \
  ~/.local/share/applications/io.github.antinomypa.rewaita-qt.desktop

install -Dm644 data/icons/hicolor/scalable/apps/io.github.antinomypa.rewaita-qt.svg \
  ~/.local/share/icons/hicolor/scalable/apps/io.github.antinomypa.rewaita-qt.svg

update-desktop-database ~/.local/share/applications 2>/dev/null || true
gtk-update-icon-cache ~/.local/share/icons/hicolor 2>/dev/null || true
kbuildsycoca6 --noincremental 2>/dev/null || true
```

Then run:

```bash
rewaita-qt
```

> On distributions that enforce PEP 668, `pip install --user` may fail with
> `externally-managed-environment`. In that case, use `./run.sh` or a virtual
> environment.

---

## Flatpak

The Flatpak uses:

- `org.kde.Platform` / `org.kde.Sdk` 6.11
- `io.qt.PySide.BaseApp` 6.11 (includes Python 3.13 and PySide6)

A local build produces:

```text
rewaita-qt.flatpak
```

The bundle is not tracked by git; build it locally:

```bash
./flatpak/build-source.sh

flatpak run --command=flathub-build org.flatpak.Builder \
  flatpak/io.github.antinomypa.rewaita-qt.json

flatpak build-bundle repo rewaita-qt.flatpak \
  io.github.antinomypa.rewaita-qt
```

Install and run:

```bash
flatpak install --user -y ./rewaita-qt.flatpak
# System-wide alternative:
# sudo flatpak install --system -y ./rewaita-qt.flatpak

flatpak run io.github.antinomypa.rewaita-qt
```

See [`flatpak/README.md`](flatpak/README.md) for build details, the Flathub
checklist and the system-wide install workflow.

### Flatpak permissions

The app needs access to these host paths:

```text
~/.config/gtk-3.0              read/write
~/.config/gtk-4.0              read/write
~/.config/autostart            read/write
~/.local/share/gtksourceview-5 read/write
~/.config                      read-only
```

`~/.config` is mounted read-only because KDE replaces `kdeglobals` atomically
with a new inode. A single-file bind mount would keep showing the old palette
until the sandbox restarted; the directory mount lets the running app follow
Plasma color changes immediately. The more specific GTK/autostart paths above
remain writable.

Preferences, theme symlinks and backups stay inside the Flatpak sandbox:

```text
~/.var/app/io.github.antinomypa.rewaita-qt/data/rewaita-qt/
```

The app also uses `--talk-name=ca.desrt.dconf` and a bundled dconf module for
hot reload.

---

## CLI

```bash
rewaita-qt --list
rewaita-qt --theme=dracula
rewaita-qt --theme=material-palenight
rewaita-qt --background
```

Flatpak equivalents:

```bash
flatpak run io.github.antinomypa.rewaita-qt --list
flatpak run io.github.antinomypa.rewaita-qt --theme=dracula
flatpak run io.github.antinomypa.rewaita-qt --background
```

Theme names follow the original Rewaita rules: emoji are removed, spaces become
dashes, and the name is lowercase.

Examples:

- `Dracula 🧛🏻‍♂️` → `dracula`
- `Material Palenight 🌙` → `material-palenight`

`--theme` chooses the light or dark theme directory based on the current
desktop color scheme.

---

## Custom Themes

The **Custom** tab contains the Qt port of the original Rewaita theme editor.

- Choose a color for the main, success, destructive, warning, interface and
  named palette slots.
- Pick whether the theme targets light or dark mode.
- Add extra CSS rules in the editor.
- Load an existing light or dark theme from the **Edit existing** dropdown to
  edit it, or use **New Theme** to start from the defaults.
- **Save Theme** writes a normal Rewaita CSS file and refreshes the theme cards
  on the Theming tab immediately.

Theme names are required. Custom themes are saved as:

```text
~/.local/share/rewaita-qt/themes/light/<name>.css
~/.local/share/rewaita-qt/themes/dark/<name>.css
```

In the Flatpak, the same directory is inside the sandbox:

```text
~/.var/app/io.github.antinomypa.rewaita-qt/data/rewaita-qt/themes/
```

**Open Save Folder** opens the themes directory. Saving with the same name as a
bundled theme creates a user override instead of modifying the packaged theme
asset.

---

## Hot Reload

Hot reload is experimental.

### Source / pip install

After applying a theme, Rewaita temporarily toggles:

```bash
org.gnome.desktop.a11y.interface high-contrast
```

This emits a settings change that prompts running GTK applications to reload
their stylesheet. The original value is restored afterwards, so an existing
accessibility preference is not changed.

This depends on `gsettings-desktop-schemas`, and some GTK applications may still
need to be restarted.

### Flatpak

The Flatpak builds a small dconf module and points `GIO_EXTRA_MODULES` at it.
With `ca.desrt.dconf`, that module reaches the **host** dconf service instead of
the sandbox. The same high-contrast toggle then reaches host GTK applications.

The toggle is still experimental; a GTK application that does not react to
settings changes should be restarted.

---

## Plasma Notes

1. **Only GTK applications are affected.** Plasma, Dolphin, Konsole and other
   Qt applications keep their own theme.
2. Flatpak GTK applications still need filesystem access to the GTK config
   directory:

   ```bash
   flatpak override --user --filesystem=xdg-config/gtk-4.0:rw
   # Optional for GTK3 applications
   flatpak override --user --filesystem=xdg-config/gtk-3.0:rw
   ```

3. Light/dark mode is read from the XDG Desktop Portal. On Plasma 6,
   `xdg-desktop-portal-kde` provides `color-scheme`. If the portal is
   unavailable, Rewaita falls back to `~/.config/gtk-4.0/settings.ini` and
   `gsettings`.
4. Accent color is selected manually on Plasma; Rewaita does not read the GNOME
   accent setting.
5. **Run in Background** hides the window to the system tray and keeps watching
   the desktop light/dark setting. **Start at Login** is a separate option:
   - Source: the autostart entry uses the project `run.sh`.
   - pip install: it uses the `rewaita-qt` command.
   - Flatpak: it uses `flatpak run io.github.antinomypa.rewaita-qt`.
6. Saved themes are re-applied when the app starts, so a theme that was
   overwritten while Rewaita was not running is restored.
7. `gtk.css` is shared by several desktop tools. KDE's GTK settings module,
   Noctalia, Gradience and similar tools may rewrite it when the system theme
   changes. Use **Re-apply Current Theme** in the app, or click the theme card
   again. Rewaita follows the last writer.
8. In Flatpak, the Qt palette follows live Plasma color changes through the
   host `kdeglobals` file and the read-only `~/.config` mount.

---

## Project Structure

```text
rewaita-qt/
├── data/                         # .desktop, AppStream metadata and install icon
├── flatpak/                      # Flatpak manifest and local build script
│   ├── io.github.antinomypa.rewaita-qt.json
│   ├── build-source.sh
│   ├── dconf-override.patch
│   └── README.md
├── rewaita_qt/
│   ├── app.py                    # entry point, CLI, single instance
│   ├── desktop.py                # portal color scheme, autostart, dconf hot reload
│   ├── engine.py                 # GTK4/GTK3 CSS generation
│   ├── qt_palette.py             # Plasma palette -> Qt palette (Flatpak)
│   ├── themes.py                 # theme discovery and color parsing
│   ├── preferences.py            # prefs.json
│   ├── paths.py                  # host/sandbox paths
│   ├── colors.py                 # color helpers
│   ├── data/
│   │   ├── themes/light|dark/    # bundled themes
│   │   ├── themes/window-controls/
│   │   ├── templates/            # gtk3 / GtkSourceView / custom theme templates
│   │   └── icons/
│   └── ui/
│       ├── main_window.py
│       ├── theme_page.py
│       ├── theme_card.py
│       ├── flow_layout.py
│       ├── custom_page.py
│       ├── accent_box.py
│       ├── options_box.py
│       ├── fine_tune_page.py
│       └── window_control_box.py
├── pyproject.toml
├── requirements.txt
├── MANIFEST.in
├── README.md
└── run.sh
```

---

## Development

This Qt port, including the PySide6 user interface, the Flatpak packaging and
this documentation, was written with **OpenCode + DeepSeek**.

The original Rewaita theme engine and theme assets come from the upstream
[Rewaita](https://github.com/SwordPuffin/Rewaita) project by Nathan Perlman.

---

## Credits

- Original project: [SwordPuffin/Rewaita](https://github.com/SwordPuffin/Rewaita)
- Original author: Nathan Perlman
- Qt / Plasma port: Antinomy, built with OpenCode + DeepSeek
- Bundled theme palette inspiration: the original Rewaita theme collection

---

## License

This program is free software: you can redistribute it and/or modify it under
the terms of the GNU General Public License as published by the Free Software
Foundation, either version 3 of the License, or (at your option) any later
version.

SPDX-License-Identifier: GPL-3.0-or-later
