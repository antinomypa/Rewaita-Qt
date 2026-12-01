# ui/theme_card.py
#
# SPDX-License-Identifier: GPL-3.0-or-later

"""A small clickable preview card for one GTK theme."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication, QFrame, QLabel, QVBoxLayout

from ..colors import qcolor_from_css, resolve_color
from ..themes import SWATCH_KEYS, ThemeInfo


def _readable_text(background: QColor, foreground: QColor) -> QColor:
    if abs(background.lightness() - foreground.lightness()) > 45:
        return foreground
    return QColor("#ffffff") if background.lightness() < 128 else QColor("#111111")


class ThemeCard(QFrame):
    clicked = Signal()

    def __init__(self, theme: ThemeInfo, sample_text: str, parent=None):
        super().__init__(parent)
        self.theme = theme

        colors = theme.colors
        background = qcolor_from_css(
            resolve_color(colors, "window-bg-color", "#f6f6f6"), "#f6f6f6"
        )
        foreground = qcolor_from_css(
            resolve_color(colors, "window-fg-color", "#111111"), "#111111"
        )
        foreground = _readable_text(background, foreground)
        preview_color = qcolor_from_css(
            resolve_color(colors, "card-bg-color", background.name()), background.name()
        )
        preview_text = _readable_text(preview_color, foreground)
        self._background = background.name()
        self._foreground = foreground.name()

        self.setObjectName("themeCard")
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setFixedSize(240, 150)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setToolTip(f"{theme.name} ({theme.theme_type})")
        self.setProperty("selected", False)
        self._apply_style()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(7)

        preview = QFrame(self)
        preview.setObjectName("themePreview")
        preview.setFixedHeight(62)
        preview.setStyleSheet(
            f"""
            QFrame#themePreview {{
                background-color: {preview_color.name()};
                border-radius: 7px;
            }}
            """
        )
        preview_layout = QVBoxLayout(preview)
        preview_layout.setContentsMargins(10, 7, 10, 7)

        quote = QLabel(sample_text, preview)
        quote.setWordWrap(True)
        quote.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
        quote.setStyleSheet(
            f"color: {preview_text.name()}; font-size: 9pt; background: transparent;"
        )
        preview_layout.addWidget(quote)

        title = QLabel(theme.name, self)
        title.setStyleSheet(
            f"color: {foreground.name()}; font-weight: 600; background: transparent;"
        )

        dots = QLabel(self)
        dots.setTextFormat(Qt.TextFormat.RichText)
        dots.setStyleSheet("background: transparent;")
        dot_parts: list[str] = []
        for key in SWATCH_KEYS:
            value = resolve_color(colors, key, "")
            if not value:
                continue
            color = qcolor_from_css(value, "")
            if not color.isValid():
                continue
            dot_parts.append(
                f"<span style='color:{color.name()}; font-size:15px;'>●</span>"
            )
        if dot_parts:
            dots.setText(" ".join(dot_parts))
        else:
            dots.hide()

        layout.addWidget(preview)
        layout.addWidget(title)
        layout.addWidget(dots)

        # Let clicks anywhere on the card reach the card itself.
        for widget in (preview, quote, title, dots):
            widget.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)

    def _apply_style(self) -> None:
        app = QApplication.instance()
        palette = app.palette() if app is not None else self.palette()
        highlight = palette.color(QPalette.ColorRole.Highlight).name()
        self.setStyleSheet(
            f"""
            QFrame#themeCard {{
                background-color: {self._background};
                border: 2px solid transparent;
                border-radius: 10px;
            }}
            QFrame#themeCard:hover {{
                border: 2px solid {self._foreground};
            }}
            QFrame#themeCard[selected="true"] {{
                border: 2px solid {highlight};
            }}
            """
        )

    def refresh_palette(self) -> None:
        self._apply_style()
        self.update()

    def set_selected(self, selected: bool) -> None:
        self.setProperty("selected", bool(selected))
        style = self.style()
        style.unpolish(self)
        style.polish(self)
        self.update()

    def mouseReleaseEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()
        super().mouseReleaseEvent(event)

    def keyPressEvent(self, event) -> None:
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space):
            self.clicked.emit()
            event.accept()
            return
        super().keyPressEvent(event)
