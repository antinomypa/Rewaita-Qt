# ui/accent_box.py
#
# SPDX-License-Identifier: GPL-3.0-or-later

"""Manual accent color picker used on Plasma (no GNOME accent setting)."""

from __future__ import annotations

from PySide6.QtCore import QRectF, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import (
    QAbstractButton,
    QButtonGroup,
    QGroupBox,
    QHBoxLayout,
)

ACCENTS = [
    ("'blue'", "#3584e4", "Blue"),
    ("'teal'", "#2190a4", "Teal"),
    ("'green'", "#3a944a", "Green"),
    ("'yellow'", "#c88800", "Yellow"),
    ("'orange'", "#ed5b00", "Orange"),
    ("'red'", "#e62d42", "Red"),
    ("'pink'", "#d56199", "Pink"),
    ("'purple'", "#9141ac", "Purple"),
    ("'slate'", "#6f8396", "Slate"),
]


class SwatchButton(QAbstractButton):
    def __init__(self, color: str, name: str, parent=None):
        super().__init__(parent)
        self._color = QColor(color)
        self.setCheckable(True)
        self.setFixedSize(32, 32)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip(name)

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(self.rect()).adjusted(5.5, 5.5, -5.5, -5.5)

        painter.setPen(QPen(QColor(0, 0, 0, 70), 1))
        painter.setBrush(self._color)
        painter.drawEllipse(rect)

        if self.isChecked():
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(QColor("#ffffff"), 2.5))
            painter.drawEllipse(rect.adjusted(-1.5, -1.5, 1.5, 1.5))
            painter.setPen(QPen(QColor(0, 0, 0, 140), 1))
            painter.drawEllipse(rect.adjusted(-3.5, -3.5, 3.5, 3.5))


class AccentBox(QGroupBox):
    changed = Signal(str)

    def __init__(self, current: str = "'blue'", parent=None):
        super().__init__("Accent Color", parent)
        self.setToolTip(
            "The accent is picked manually on Plasma. GTK4 themes use it for "
            "selected rows, switches, buttons and similar widgets."
        )

        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 8, 12, 8)
        layout.setSpacing(8)

        self._group = QButtonGroup(self)
        self._group.setExclusive(True)
        self._buttons: dict[str, SwatchButton] = {}

        for value, color, name in ACCENTS:
            button = SwatchButton(color, name, self)
            button.clicked.connect(
                lambda _checked=False, v=value: self.changed.emit(v)
            )
            self._group.addButton(button)
            self._buttons[value] = button
            layout.addWidget(button)

        layout.addStretch()
        self.set_current(current)

    def set_current(self, value: str) -> None:
        button = self._buttons.get(value or "'blue'")
        if button is not None:
            button.setChecked(True)
