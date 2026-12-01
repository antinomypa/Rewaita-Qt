# ui/fine_tune_page.py
#
# SPDX-License-Identifier: GPL-3.0-or-later

"""Accent + GTK4 extra options page."""

from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

from .accent_box import AccentBox
from .options_box import OptionsBox


class FineTunePage(QWidget):
    changed = Signal()
    background_toggled = Signal(bool)
    autostart_toggled = Signal(bool)
    reload_requested = Signal()

    def __init__(self, prefs, parent=None):
        super().__init__(parent)
        self.prefs = prefs

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(16)

        note = QLabel(
            "The accent and extra options are appended to the generated GTK4 "
            "stylesheet. Theme cards above still show the theme's own colors."
        )
        note.setWordWrap(True)
        layout.addWidget(note)

        self.accent_box = AccentBox(str(prefs.get("accent") or "'blue'"), self)
        self.accent_box.changed.connect(self._on_accent_changed)
        layout.addWidget(self.accent_box)

        self.options_box = OptionsBox(prefs, self)
        self.options_box.changed.connect(self.changed)
        self.options_box.background_toggled.connect(self.background_toggled)
        self.options_box.autostart_toggled.connect(self.autostart_toggled)
        self.options_box.reload_requested.connect(self.reload_requested)
        layout.addWidget(self.options_box)

        layout.addStretch()

    def _on_accent_changed(self, value: str) -> None:
        self.prefs.set("accent", value)
        self.changed.emit()
