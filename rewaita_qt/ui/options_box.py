# ui/options_box.py
#
# SPDX-License-Identifier: GPL-3.0-or-later

"""GTK4 extra options and the experimental hot reload controls."""

from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFormLayout,
    QGroupBox,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)


class OptionsBox(QWidget):
    changed = Signal()
    background_toggled = Signal(bool)
    autostart_toggled = Signal(bool)
    reload_requested = Signal()

    def __init__(self, prefs, parent=None):
        super().__init__(parent)
        self.prefs = prefs

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(16)

        layout.addWidget(self._build_extra_group())
        layout.addWidget(self._build_hot_reload_group())

    # ------------------------------------------------------------------
    # Extra GTK4 options
    # ------------------------------------------------------------------

    def _build_extra_group(self) -> QGroupBox:
        group = QGroupBox("GTK4 Extra Options")
        form = QFormLayout(group)
        form.setContentsMargins(12, 12, 12, 12)
        form.setSpacing(8)

        form.addRow(
            self._check(
                "transparency",
                "Transparency",
                "Adds a transparency effect to GTK4 window backdrops.",
            )
        )
        form.addRow(
            self._check(
                "window",
                "Window Borders",
                "Draws an accent colored border and shadow around GTK4 windows.",
            )
        )
        form.addRow(
            self._check(
                "sharp",
                "Sharp Corners",
                "Gives GTK4 (and GTK3) elements square corners.",
            )
        )
        form.addRow(
            self._check(
                "accent-tabs",
                "Use Accent Color for Selected Tabs",
                "Applies to GTK4 applications only.",
            )
        )
        form.addRow(
            self._check(
                "modify-gtk3-theme",
                "Also Generate GTK-3.0 Theme",
                "Useful if you still run GTK3 applications on Plasma.",
            )
        )
        form.addRow(
            self._check(
                "run-in-background",
                "Run in Background",
                "Closing the window keeps Rewaita running in the tray and "
                "watching the desktop light/dark setting. This option alone "
                "does not start the app at login.",
            )
        )
        form.addRow(
            self._check(
                "autostart",
                "Start at Login",
                "Creates ~/.config/autostart/rewaita-qt.desktop. If Run in "
                "Background is enabled it starts hidden in the tray.",
            )
        )

        accent_fg = self._combo(
            "accent-fg",
            ["In Neither", "In Dark Mode", "In Light Mode", "In Both"],
            "Choose when the accent color uses a light text color. Useful for "
            "dark or saturated accents.",
        )
        form.addRow("Accent Foreground", accent_fg)

        blur = self._combo(
            "blur",
            ["No Blur", "Full Window", "Dialogs / Popovers"],
            "GTK 4.16+ only. Uses the GTK backdrop-filter CSS feature.",
        )
        form.addRow("Application Blur", blur)

        return group

    def _build_hot_reload_group(self) -> QGroupBox:
        group = QGroupBox("Hot Reload (experimental)")
        layout = QVBoxLayout(group)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(8)

        description = QLabel(
            "After applying a theme, Rewaita toggles "
            "<code>org.gnome.desktop.a11y.interface high-contrast</code> to make "
            "running GTK applications reload their stylesheet. This is the "
            "original GNOME trick; on Plasma it depends on "
            "<code>gsettings-desktop-schemas</code> being installed and may do "
            "nothing, in which case restart the GTK app manually."
        )
        description.setWordWrap(True)
        description.setToolTip(
            "The key is toggled on and off, so it should not change the "
            "accessibility setting in the end."
        )
        layout.addWidget(description)

        enable = QCheckBox("Enable hot reload after applying a theme", group)
        enable.setChecked(bool(self.prefs.get("hot-reload", True)))
        enable.toggled.connect(self._on_hot_reload_toggled)
        layout.addWidget(enable)

        button = QPushButton("Reload running GTK apps now", group)
        button.clicked.connect(self.reload_requested.emit)
        layout.addWidget(button)

        return group

    # ------------------------------------------------------------------
    # Widget helpers
    # ------------------------------------------------------------------

    def _check(self, key: str, label: str, tooltip: str) -> QCheckBox:
        checkbox = QCheckBox(label, self)
        checkbox.setChecked(bool(self.prefs.get(key)))
        checkbox.setToolTip(tooltip)
        checkbox.toggled.connect(
            lambda checked, k=key: self._on_check_toggled(k, checked)
        )
        return checkbox

    def _combo(self, key: str, items: list[str], tooltip: str) -> QComboBox:
        combo = QComboBox(self)
        combo.addItems(items)
        try:
            index = int(self.prefs.get(key) or 0)
        except (TypeError, ValueError):
            index = 0
        combo.setCurrentIndex(max(0, min(index, combo.count() - 1)))
        combo.setToolTip(tooltip)
        combo.currentIndexChanged.connect(
            lambda value, k=key: self._on_combo_changed(k, value)
        )
        return combo

    def _on_check_toggled(self, key: str, checked: bool) -> None:
        self.prefs.set(key, bool(checked))
        if key == "run-in-background":
            self.background_toggled.emit(bool(checked))
            return
        if key == "autostart":
            self.autostart_toggled.emit(bool(checked))
            return
        if key == "hot-reload":
            return
        self.changed.emit()

    def _on_combo_changed(self, key: str, value: int) -> None:
        self.prefs.set(key, int(value))
        self.changed.emit()

    def _on_hot_reload_toggled(self, checked: bool) -> None:
        self.prefs.set("hot-reload", bool(checked))
