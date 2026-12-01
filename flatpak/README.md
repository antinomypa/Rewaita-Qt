# Flatpak

This directory contains the Flatpak manifest for Rewaita Qt. It uses:

- `org.kde.Platform` / `org.kde.Sdk` 6.11
- `io.qt.PySide.BaseApp` 6.11 (provides Python 3.13 + PySide6)

## Build

From the project root:

```bash
# Flathub user remote (only needed once)
flatpak remote-add --user --if-not-exists flathub \
  https://flathub.org/repo/flathub.flatpakrepo

# Package the current source tree
./flatpak/build-source.sh

# Build and export to ./repo using the Flatpak Builder app
flatpak run --command=flathub-build org.flatpak.Builder \
  flatpak/io.github.swordpuffin.rewaita-qt.json
```

`flathub-build` creates `builddir/` and `repo/` in the current directory.
The first build downloads `org.kde.Sdk` 6.11, `org.kde.Platform` 6.11 and
`io.qt.PySide.BaseApp` 6.11. They are large, but shared with other Flatpak
applications.

## Install

Create and install a redistributable bundle:

```bash
flatpak build-bundle repo \
  rewaita-qt.flatpak \
  io.github.swordpuffin.rewaita-qt

flatpak install --user -y ./rewaita-qt.flatpak
# 系统级安装（需要 root/polkit）：
# sudo flatpak install --system -y ./rewaita-qt.flatpak
```

Alternatively, add `repo/` as a local remote and install from it:

```bash
flatpak --user remote-add --if-not-exists --no-gpg-verify \
  rewaita-local "file://$PWD/repo"
flatpak install --user -y rewaita-local io.github.swordpuffin.rewaita-qt
```

## Run

```bash
flatpak run io.github.swordpuffin.rewaita-qt
flatpak run io.github.swordpuffin.rewaita-qt --list
flatpak run io.github.swordpuffin.rewaita-qt --theme=dracula
```

## Publish on Flathub

For a real Flathub submission, replace the local archive source with a
pinned git source:

```json
{
    "type": "git",
    "url": "https://github.com/SwordPuffin/Rewaita.git",
    "tag": "v1.1.8c",
    "commit": "..."
}
```

The source directory must contain the `rewaita_qt` package at its root.
`build-source.sh` and the generated archive are only for local builds.

Before submitting to Flathub, also:

- push the project to a public git repository and pin a tag/commit
- add at least one screenshot to the AppStream metainfo
- run `flatpak-builder-lint` and `appstreamcli validate` on the manifest and
  metainfo

## Permissions

The manifest grants write access to the host copies of:

- `~/.config/gtk-3.0`
- `~/.config/gtk-4.0`
- `~/.config/autostart`
- `~/.local/share/gtksourceview-5`

It also grants **read-only** access to `~/.config`. This is needed because
KDE replaces `kdeglobals` atomically (new inode); a single-file bind mount
would keep showing the old palette until the sandbox restarts. The directory
mount lets the running app follow Plasma color changes without a restart.
The more specific GTK/autostart paths above remain writable.

It also grants D-Bus access to `ca.desrt.dconf`, used by the bundled dconf
module for hot reload. Preferences, theme symlinks and backups stay in the
Flatpak sandbox:

```text
~/.var/app/io.github.swordpuffin.rewaita-qt/data/rewaita-qt/
```

## Hot reload

Hot reload works in the Flatpak. A small dconf module is built into the app
and `GIO_EXTRA_MODULES` points at its GIO backend. With the
`--talk-name=ca.desrt.dconf` permission, that backend talks to the host dconf
service, so toggling the GNOME high-contrast key reaches host GTK apps.

The toggle reads the current value and restores it afterwards, so it does not
change an existing accessibility preference. It is still an experimental
feature: a GTK app that does not listen for settings changes will need a
manual restart.
