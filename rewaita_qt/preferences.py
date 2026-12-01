# preferences.py
#
# SPDX-License-Identifier: GPL-3.0-or-later

"""Small JSON backed preference store.

Defaults intentionally mirror the original Rewaita preferences, minus the
settings that only applied to GNOME Shell/Cinnamon/Firefox.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from .paths import PREFS_FILE


class Preferences:
    DEFAULTS = {
        "light-theme": "default",
        "dark-theme": "default",
        "window-controls": "default",
        "modify-gtk3-theme": True,
        "run-in-background": True,
        "autostart": True,
        "transparency": False,
        "window": False,
        "sharp": False,
        "accent-fg": 0,
        "accent-tabs": False,
        "blur": 0,
        "accent": "'blue'",
        # Experimental: toggle the GNOME accessibility key to make running
        # GTK apps reload their CSS. Kept because the user wants to test it.
        "hot-reload": True,
    }

    def __init__(self, path: Path | None = None):
        self.path = Path(path) if path else PREFS_FILE
        self._data = dict(self.DEFAULTS)
        self.load()

    def load(self) -> None:
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                self._data.update(raw)
        except (OSError, ValueError):
            self._data = dict(self.DEFAULTS)

        for key, value in self.DEFAULTS.items():
            self._data.setdefault(key, value)

    def get(self, key: str, default=None):
        if key in self._data:
            return self._data[key]
        return self.DEFAULTS.get(key, default)

    def set(self, key: str, value) -> None:
        self._data[key] = value
        self.save()

    def update(self, values: dict) -> None:
        self._data.update(values)
        self.save()

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(self.path.suffix + ".tmp")
        tmp.write_text(
            json.dumps(self._data, indent=4, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        os.replace(tmp, self.path)

    def get_all(self) -> dict:
        return dict(self._data)
