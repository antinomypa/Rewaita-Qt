# ui/theme_page.py
#
# SPDX-License-Identifier: GPL-3.0-or-later

"""Theme selection page: light/dark grids plus GTK window controls."""

from __future__ import annotations

from PySide6.QtCore import Qt, QUrl, Signal
from PySide6.QtGui import QDesktopServices, QPalette
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from ..desktop import open_path
from ..paths import GTK4_CONFIG_DIR
from ..themes import list_themes
from .flow_layout import FlowLayout
from .theme_card import ThemeCard
from .window_control_box import WindowControlBox

WIKI_URL = "https://github.com/SwordPuffin/Rewaita/wiki"
SAMPLE_TEXT = "Sphinx of black quartz."


class ThemePage(QWidget):
    theme_selected = Signal(str, str)  # filename, theme type
    reset_requested = Signal(str)
    reapply_requested = Signal()
    window_control_changed = Signal(str)

    def __init__(self, prefs, parent=None):
        super().__init__(parent)
        self.prefs = prefs
        self._cards: dict[str, list[ThemeCard]] = {"light": [], "dark": []}
        self._flows: dict[str, FlowLayout] = {}
        self._holders: dict[str, QWidget] = {}
        self._resets: dict[str, QToolButton] = {}
        self._toggles: dict[str, QToolButton] = {}
        self._counts: dict[str, QLabel] = {}
        self._section_visible = {"light": True, "dark": True}

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(14)

        hint = QLabel(
            "These themes are written to <code>~/.config/gtk-4.0/gtk.css</code> "
            "and only affect GTK4 applications. Plasma and other Qt apps keep "
            "their own theme."
        )
        hint.setTextFormat(Qt.TextFormat.RichText)
        hint.setWordWrap(True)
        layout.addWidget(hint)

        top = QHBoxLayout()
        top.setSpacing(8)

        wiki = QPushButton("Wiki", self)
        wiki.clicked.connect(
            lambda _checked=False: QDesktopServices.openUrl(QUrl(WIKI_URL))
        )
        top.addWidget(wiki)

        refresh = QPushButton("Refresh Themes", self)
        refresh.setToolTip("Re-scan the theme folders for new .css files.")
        refresh.clicked.connect(lambda _checked=False: self.reload_themes())
        top.addWidget(refresh)

        open_config = QPushButton("Open GTK4 Config Folder", self)
        open_config.setToolTip(f"Open {GTK4_CONFIG_DIR}")
        open_config.clicked.connect(
            lambda _checked=False: open_path(GTK4_CONFIG_DIR)
        )
        top.addWidget(open_config)

        reapply = QPushButton("Re-apply Current Theme", self)
        reapply.setToolTip(
            "Write gtk.css again. Useful if another GTK configuration tool "
            "overwrote it."
        )
        reapply.clicked.connect(
            lambda _checked=False: self.reapply_requested.emit()
        )
        top.addWidget(reapply)

        top.addStretch()
        layout.addLayout(top)

        for theme_type in ("light", "dark"):
            self._build_section(layout, theme_type)

        self.window_controls = WindowControlBox(
            str(self.prefs.get("window-controls") or "default"), self
        )
        self.window_controls.changed.connect(self.window_control_changed)
        layout.addWidget(self.window_controls)
        layout.addStretch()

        self.reload_themes(update_active=False)
        self.refresh_active()

    # ------------------------------------------------------------------
    # Layout
    # ------------------------------------------------------------------

    def _build_section(self, parent_layout: QVBoxLayout, theme_type: str) -> None:
        separator = QFrame(self)
        separator.setFrameShape(QFrame.Shape.HLine)
        separator.setFrameShadow(QFrame.Shadow.Sunken)
        parent_layout.addWidget(separator)

        header = QHBoxLayout()
        header.setSpacing(8)

        title = QLabel(theme_type.capitalize(), self)
        title_font = title.font()
        title_font.setPointSizeF(13.0)
        title_font.setBold(True)
        title.setFont(title_font)
        header.addWidget(title)

        count = QLabel(self)
        count.setForegroundRole(QPalette.ColorRole.PlaceholderText)
        header.addWidget(count)
        header.addStretch()

        reset = QToolButton(self)
        reset.setText("Reset")
        reset.setToolTip(f"Reset the {theme_type} theme to the GTK default")
        reset.clicked.connect(
            lambda _checked=False, t=theme_type: self.reset_requested.emit(t)
        )
        header.addWidget(reset)

        toggle = QToolButton(self)
        toggle.setText("▾")
        toggle.setToolTip("Collapse / expand")
        toggle.setAutoRaise(True)
        header.addWidget(toggle)
        parent_layout.addLayout(header)

        holder = QWidget(self)
        holder.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred
        )
        flow = FlowLayout(holder, h_spacing=12, v_spacing=12)
        flow.setContentsMargins(0, 4, 0, 0)
        parent_layout.addWidget(holder)

        self._flows[theme_type] = flow
        self._holders[theme_type] = holder
        self._resets[theme_type] = reset
        self._toggles[theme_type] = toggle
        self._counts[theme_type] = count

        toggle.clicked.connect(
            lambda _checked=False, t=theme_type: self._toggle_section(t)
        )

    def _toggle_section(self, theme_type: str) -> None:
        holder = self._holders[theme_type]
        visible = not self._section_visible[theme_type]
        self._section_visible[theme_type] = visible
        holder.setVisible(visible)
        self._resets[theme_type].setVisible(visible)
        self._toggles[theme_type].setText("▾" if visible else "▸")

    @staticmethod
    def _clear_layout(layout) -> None:
        while layout.count():
            item = layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

    # ------------------------------------------------------------------
    # Theme list
    # ------------------------------------------------------------------

    def reload_themes(self, update_active: bool = True) -> None:
        for theme_type in ("light", "dark"):
            flow = self._flows[theme_type]
            self._clear_layout(flow)
            self._cards[theme_type] = []

            themes = list_themes(theme_type)
            self._counts[theme_type].setText(f"({len(themes)})")

            if not themes:
                empty = QLabel("No themes found in the data directory.", self)
                empty.setForegroundRole(QPalette.ColorRole.PlaceholderText)
                flow.addWidget(empty)
                continue

            for theme in themes:
                card = ThemeCard(theme, SAMPLE_TEXT, self._holders[theme_type])
                card.clicked.connect(
                    lambda t=theme: self.theme_selected.emit(
                        t.filename, t.theme_type
                    )
                )
                flow.addWidget(card)
                self._cards[theme_type].append(card)

        if update_active:
            self.refresh_active()

    def refresh_active(self) -> None:
        for theme_type in ("light", "dark"):
            active = str(self.prefs.get(f"{theme_type}-theme") or "default")
            self.set_active(theme_type, active)

    def set_active(self, theme_type: str, filename: str) -> None:
        for card in self._cards.get(theme_type, []):
            card.set_selected(card.theme.filename == filename)

    def refresh_palette(self) -> None:
        for cards in self._cards.values():
            for card in cards:
                card.refresh_palette()
        self.window_controls.refresh_palette()
        self.update()
