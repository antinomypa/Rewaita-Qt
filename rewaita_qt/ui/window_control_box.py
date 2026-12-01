# ui/window_control_box.py
#
# SPDX-License-Identifier: GPL-3.0-or-later

"""GTK4 client-side decoration button presets with painted previews."""

from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import (
    QColor,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPalette,
    QPen,
)
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QGroupBox,
    QLabel,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from .flow_layout import FlowLayout

CONTROLS = [
    ("default", "Default"),
    ("breeze", "Breeze"),
    ("colored", "Colored"),
    ("macos", "macOS"),
    ("mint", "Mint"),
    ("hidden", "Hidden"),
]


def _rounded_titlebar(painter: QPainter, rect: QRectF) -> None:
    path = QPainterPath()
    path.addRoundedRect(rect, 7, 7)
    gradient = QLinearGradient(rect.topLeft(), rect.bottomLeft())
    gradient.setColorAt(0, QColor("#343b49"))
    gradient.setColorAt(1, QColor("#232833"))
    painter.fillPath(path, gradient)
    painter.setPen(QPen(QColor(255, 255, 255, 26), 1))
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.drawPath(path)


def _circle(painter: QPainter, rect: QRectF, color: QColor) -> None:
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(color)
    painter.drawEllipse(rect)
    painter.setBrush(Qt.BrushStyle.NoBrush)


def _glyph_minimize(
    painter: QPainter, rect: QRectF, color: QColor, chevron: bool = False
) -> None:
    painter.setPen(QPen(color, 1.6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    painter.setBrush(Qt.BrushStyle.NoBrush)
    if chevron:
        path = QPainterPath()
        path.moveTo(rect.left() + 4.5, rect.center().y() - 1.8)
        path.lineTo(rect.center().x(), rect.center().y() + 2.0)
        path.lineTo(rect.right() - 4.5, rect.center().y() - 1.8)
        painter.drawPath(path)
    else:
        painter.drawLine(
            QPointF(rect.left() + 5, rect.center().y()),
            QPointF(rect.right() - 5, rect.center().y()),
        )


def _glyph_maximize(
    painter: QPainter,
    rect: QRectF,
    color: QColor,
    chevron: bool = False,
    plus: bool = False,
) -> None:
    painter.setPen(QPen(color, 1.6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    painter.setBrush(Qt.BrushStyle.NoBrush)
    if chevron:
        path = QPainterPath()
        path.moveTo(rect.left() + 4.5, rect.center().y() + 1.8)
        path.lineTo(rect.center().x(), rect.center().y() - 2.0)
        path.lineTo(rect.right() - 4.5, rect.center().y() + 1.8)
        painter.drawPath(path)
    elif plus:
        painter.drawLine(
            QPointF(rect.center().x(), rect.top() + 5),
            QPointF(rect.center().x(), rect.bottom() - 5),
        )
        painter.drawLine(
            QPointF(rect.left() + 5, rect.center().y()),
            QPointF(rect.right() - 5, rect.center().y()),
        )
    else:
        painter.drawRect(rect.adjusted(5.2, 5.2, -5.2, -5.2))


def _glyph_close(painter: QPainter, rect: QRectF, color: QColor) -> None:
    painter.setPen(QPen(color, 1.6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    painter.drawLine(
        QPointF(rect.left() + 5, rect.top() + 5),
        QPointF(rect.right() - 5, rect.bottom() - 5),
    )
    painter.drawLine(
        QPointF(rect.right() - 5, rect.top() + 5),
        QPointF(rect.left() + 5, rect.bottom() - 5),
    )


class WindowControlPreview(QWidget):
    """A small painted GTK4 titlebar showing the selected button style."""

    def __init__(self, control: str, parent=None):
        super().__init__(parent)
        self.control = control
        self.setFixedHeight(54)
        self.setMinimumWidth(190)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        rect = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        _rounded_titlebar(painter, rect)

        painter.setPen(QColor("#c7ccd7"))
        font = painter.font()
        font.setPointSizeF(8.0)
        painter.setFont(font)
        painter.drawText(
            QRectF(rect.left() + 12, rect.top(), rect.width() - 92, rect.height()),
            Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
            "GTK4",
        )

        if self.control == "hidden":
            return

        size = 18.0
        gap = 7.0
        center_y = rect.center().y()
        close = QRectF(
            rect.right() - 12 - size,
            center_y - size / 2,
            size,
            size,
        )
        maximize = QRectF(
            close.left() - gap - size,
            center_y - size / 2,
            size,
            size,
        )
        minimize = QRectF(
            maximize.left() - gap - size,
            center_y - size / 2,
            size,
            size,
        )

        foreground = QColor("#d9dee8")

        if self.control == "default":
            _glyph_minimize(painter, minimize, foreground)
            _glyph_maximize(painter, maximize, foreground)
            _glyph_close(painter, close, foreground)

        elif self.control == "colored":
            _glyph_minimize(painter, minimize, QColor("#f2c94c"))
            _glyph_maximize(painter, maximize, QColor("#4cd08a"))
            _glyph_close(painter, close, QColor("#f45b69"))

        elif self.control == "breeze":
            _circle(painter, minimize, QColor("#3d4556"))
            _circle(painter, maximize, QColor("#3d4556"))
            _circle(painter, close, QColor("#c94f4f"))
            _glyph_minimize(painter, minimize, foreground, chevron=True)
            _glyph_maximize(painter, maximize, foreground, chevron=True)
            _glyph_close(painter, close, QColor("#ffffff"))

        elif self.control == "macos":
            _circle(painter, minimize, QColor("#f5c542"))
            _circle(painter, maximize, QColor("#4cd08a"))
            _circle(painter, close, QColor("#f45b69"))
            glyph = QColor("#38301f")
            _glyph_minimize(painter, minimize, glyph)
            _glyph_maximize(painter, maximize, glyph, plus=True)
            _glyph_close(painter, close, glyph)

        elif self.control == "mint":
            app = QApplication.instance()
            accent = (
                app.palette().color(QPalette.ColorRole.Highlight)
                if app is not None
                else QColor("#3daee9")
            )
            if not accent.isValid():
                accent = QColor("#3daee9")
            accent_text = (
                QColor("#ffffff") if accent.lightness() < 150 else QColor("#111111")
            )
            _glyph_minimize(painter, minimize, foreground)
            _glyph_maximize(painter, maximize, foreground)
            _circle(painter, close, accent)
            _glyph_close(painter, close, accent_text)


class WindowControlCard(QFrame):
    clicked = Signal(str)

    def __init__(self, value: str, label: str, parent=None):
        super().__init__(parent)
        self.value = value
        self.setObjectName("windowControlCard")
        self.setFixedSize(218, 102)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setProperty("selected", False)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(6)

        preview = WindowControlPreview(value, self)
        self._preview = preview
        title = QLabel(label, self)
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title_font = title.font()
        title_font.setBold(True)
        title.setFont(title_font)

        layout.addWidget(preview)
        layout.addWidget(title)

        for widget in (preview, title):
            widget.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)

        self._apply_palette_style()

    def _apply_palette_style(self) -> None:
        app = QApplication.instance()
        palette = app.palette() if app is not None else self.palette()
        highlight = palette.color(QPalette.ColorRole.Highlight).name()
        mid = palette.color(QPalette.ColorRole.Mid).name()
        self.setStyleSheet(
            f"""
            QFrame#windowControlCard {{
                background-color: transparent;
                border: 2px solid transparent;
                border-radius: 10px;
            }}
            QFrame#windowControlCard:hover {{
                border-color: {mid};
            }}
            QFrame#windowControlCard[selected="true"] {{
                border-color: {highlight};
            }}
            """
        )

    def refresh_palette(self) -> None:
        self._apply_palette_style()
        self._preview.update()
        self.update()

    def set_selected(self, selected: bool) -> None:
        self.setProperty("selected", bool(selected))
        style = self.style()
        style.unpolish(self)
        style.polish(self)
        self.update()

    def mouseReleaseEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(self.value)
        super().mouseReleaseEvent(event)

    def keyPressEvent(self, event) -> None:
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space):
            self.clicked.emit(self.value)
            event.accept()
            return
        super().keyPressEvent(event)


class WindowControlBox(QGroupBox):
    changed = Signal(str)

    def __init__(self, current: str = "default", parent=None):
        super().__init__("GTK Window Controls", parent)
        self.setToolTip(
            "Changes the minimize / maximize / close buttons of GTK4 apps. "
            "Requires GTK4 apps to use client-side decorations."
        )
        self.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred
        )

        outer = QVBoxLayout(self)
        outer.setContentsMargins(12, 10, 12, 10)
        outer.setSpacing(8)

        hint = QLabel(
            "Preview of minimize / maximize / close on a GTK4 titlebar. "
            "The actual rendering is done by the GTK app.",
            self,
        )
        hint.setWordWrap(True)
        hint.setForegroundRole(QPalette.ColorRole.PlaceholderText)
        outer.addWidget(hint)

        holder = QWidget(self)
        holder.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred
        )
        flow = FlowLayout(holder, h_spacing=12, v_spacing=12)
        flow.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(holder)

        self._cards: dict[str, WindowControlCard] = {}
        for value, label in CONTROLS:
            card = WindowControlCard(value, label, holder)
            card.clicked.connect(self._on_card_clicked)
            self._cards[value] = card
            flow.addWidget(card)

        self.set_current(current)

    def _on_card_clicked(self, value: str) -> None:
        self.set_current(value)
        self.changed.emit(value)

    def set_current(self, value: str) -> None:
        value = value or "default"
        for card_value, card in self._cards.items():
            card.set_selected(card_value == value)

    def refresh_palette(self) -> None:
        for card in self._cards.values():
            card.refresh_palette()
        self.update()
