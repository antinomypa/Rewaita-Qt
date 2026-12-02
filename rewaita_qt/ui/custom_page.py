# custom_page.py
#
# SPDX-License-Identifier: GPL-3.0-or-later

"""Custom theme editor: color palette + extra CSS, with existing-theme editing."""

from __future__ import annotations

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import (
    QColor,
    QFontDatabase,
    QFontMetricsF,
    QIcon,
    QPainter,
    QPalette,
    QPen,
    QPixmap,
)
from PySide6.QtWidgets import (
    QButtonGroup,
    QColorDialog,
    QComboBox,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QRadioButton,
    QVBoxLayout,
    QWidget,
)

from ..colors import qcolor_from_css
from ..desktop import open_path
from ..paths import TEMPLATE_DIR, THEMES_DIR
from ..themes import list_themes, parse_css_colors

EXTRA_CSS_MARKER = "/* Enter any extra CSS here */"

# (bundle title, description, [(css variable, label, default color), ...])
COLOR_BUNDLES = [
    (
        "Main Colors",
        "Used as the main window colors.",
        [
            ("--window-bg-color", "Window Background Color", "#222226"),
            ("--window-fg-color", "Window Text Color", "#ffffff"),
        ],
    ),
    (
        "Success Colors",
        "Used to indicate successful actions or high levels.",
        [
            ("--success-color", "Standalone Color", "#78e9ab"),
            ("--success-bg-color", "Background Color", "#26a269"),
            ("--success-fg-color", "Text Color", "#ffffff"),
        ],
    ),
    (
        "Destructive Colors",
        "Used on buttons for destruction or dangerous actions such as deleting files.",
        [
            ("--destructive-color", "Standalone Color", "#ff938c"),
            ("--destructive-bg-color", "Background Color", "#c01c28"),
            ("--destructive-fg-color", "Text Color", "#ffffff"),
        ],
    ),
    (
        "Warning Colors",
        "Used on widgets to indicate warnings or caution.",
        [
            ("--warning-color", "Standalone Color", "#ffc252"),
            ("--warning-bg-color", "Background Color", "#cd9309"),
            ("--warning-fg-color", "Text Color", "#000000"),
        ],
    ),
    (
        "Interface Colors",
        "Used on most background UI elements such as text views, buttons and headerbars.",
        [
            ("--view-bg-color", "Text View Background Color", "#1d1d20"),
            ("--view-fg-color", "Text Color", "#ffffff"),
            ("--headerbar-bg-color", "Headerbar Background Color", "#2e2e32"),
            ("--headerbar-fg-color", "Text Color", "#ffffff"),
            ("--card-bg-color", "Button / Frame Background Color", "#34343a"),
            ("--card-fg-color", "Text Color", "#ffffff"),
        ],
    ),
    (
        "Named Colors",
        "Palette colors used to separate UI elements and give the theme its character.",
        [
            ("--blue-1", "Blue", "#99c1f1"),
            ("--blue-2", "Teal", "#62a0ea"),
            ("--green-1", "Green", "#8ff0a4"),
            ("--yellow-1", "Yellow", "#f9f06b"),
            ("--orange-1", "Orange", "#ffbe6f"),
            ("--red-1", "Red", "#f66151"),
            ("--purple-1", "Pink", "#dc8add"),
            ("--purple-2", "Purple", "#c061cb"),
            ("--brown-1", "Brown", "#cdab8f"),
            ("--light-1", "Light", "#ffffff"),
            ("--light-5", "Slate", "#9a9996"),
            ("--dark-1", "Dark", "#77767b"),
        ],
    ),
]

DEFAULT_COLORS = {
    variable: default
    for _title, _description, entries in COLOR_BUNDLES
    for variable, _label, default in entries
}


class ColorButton(QPushButton):
    """A compact button that shows a color swatch and opens a color dialog."""

    def __init__(self, color: str, parent=None):
        super().__init__(parent)
        self._color = QColor(color)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setIconSize(QSize(18, 18))
        self.setMinimumWidth(118)
        self.clicked.connect(self._choose_color)
        self._refresh()

    def color(self) -> QColor:
        return QColor(self._color)

    def set_color(self, color: str | QColor) -> None:
        value = QColor(color)
        if value.isValid():
            self._color = value
            self._refresh()

    def _refresh(self) -> None:
        pixmap = QPixmap(18, 18)
        pixmap.fill(self._color)
        painter = QPainter(pixmap)
        painter.setPen(QPen(QColor(0, 0, 0, 90), 1))
        painter.drawRect(0, 0, 17, 17)
        painter.end()
        self.setIcon(QIcon(pixmap))
        self.setText(self._color.name().upper())
        self.setToolTip(f"Choose color ({self._color.name()})")

    def _choose_color(self, *_args) -> None:
        color = QColorDialog.getColor(self._color, self, "Select Color")
        if color.isValid():
            self.set_color(color)


class CustomPage(QWidget):
    """Create a new Rewaita theme or edit an existing one."""

    def __init__(self, main_window, parent=None):
        super().__init__(parent)
        self.main_window = main_window
        self.editing_theme: tuple[str, str, object] | None = None
        self._loading_combo = False
        self.color_buttons: dict[str, ColorButton] = {}

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(14)

        intro = QLabel(
            "Create a theme from scratch or load an existing theme below. "
            "Custom themes are stored in the Rewaita data directory and appear "
            "on the Theming tab."
        )
        intro.setWordWrap(True)
        layout.addWidget(intro)

        header = QHBoxLayout()
        header.addWidget(QLabel("Edit existing:"))
        self.existing_combo = QComboBox(self)
        self.existing_combo.setMinimumWidth(280)
        self.existing_combo.currentIndexChanged.connect(self._on_existing_changed)
        header.addWidget(self.existing_combo, 1)
        new_button = QPushButton("New Theme", self)
        new_button.clicked.connect(self.start_new_theme)
        header.addWidget(new_button)
        layout.addLayout(header)

        name_row = QHBoxLayout()
        name_row.addWidget(QLabel("Theme name:"))
        self.name_edit = QLineEdit(self)
        self.name_edit.setPlaceholderText("Theme name (required)")
        self.name_edit.textChanged.connect(self._update_save_state)
        name_row.addWidget(self.name_edit, 1)

        self.light_radio = QRadioButton("Light", self)
        self.dark_radio = QRadioButton("Dark", self)
        self.type_group = QButtonGroup(self)
        self.type_group.setExclusive(True)
        self.type_group.addButton(self.light_radio)
        self.type_group.addButton(self.dark_radio)
        name_row.addWidget(self.light_radio)
        name_row.addWidget(self.dark_radio)
        layout.addLayout(name_row)

        for bundle_title, description, entries in COLOR_BUNDLES:
            group = QGroupBox(bundle_title, self)
            grid = QGridLayout(group)
            grid.setContentsMargins(12, 10, 12, 10)
            grid.setHorizontalSpacing(12)
            grid.setVerticalSpacing(8)
            grid.setColumnStretch(0, 1)

            description_label = QLabel(description, group)
            description_label.setWordWrap(True)
            description_label.setForegroundRole(QPalette.ColorRole.PlaceholderText)
            grid.addWidget(description_label, 0, 0, 1, 3)

            for row, (variable, label, default) in enumerate(entries, start=1):
                title = QLabel(label, group)
                variable_label = QLabel(variable, group)
                variable_label.setForegroundRole(QPalette.ColorRole.PlaceholderText)
                mono = QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont)
                mono.setPointSizeF(8.5)
                variable_label.setFont(mono)

                button = ColorButton(default, group)
                self.color_buttons[variable] = button
                grid.addWidget(title, row, 0)
                grid.addWidget(variable_label, row, 1)
                grid.addWidget(button, row, 2)

            layout.addWidget(group)

        css_group = QGroupBox("Extra CSS", self)
        css_layout = QVBoxLayout(css_group)
        css_layout.setContentsMargins(12, 10, 12, 10)
        self.css_editor = QPlainTextEdit(css_group)
        self.css_editor.setPlaceholderText(EXTRA_CSS_MARKER)
        self.css_editor.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        self.css_editor.setMinimumHeight(220)
        mono = QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont)
        self.css_editor.setFont(mono)
        self.css_editor.setTabStopDistance(
            QFontMetricsF(mono).horizontalAdvance(" ") * 4
        )
        css_layout.addWidget(self.css_editor)
        layout.addWidget(css_group)

        buttons = QHBoxLayout()
        open_button = QPushButton("Open Save Folder", self)
        open_button.clicked.connect(lambda _checked=False: open_path(THEMES_DIR))
        buttons.addWidget(open_button)
        buttons.addStretch()
        self.save_button = QPushButton("Save Theme", self)
        self.save_button.setEnabled(False)
        self.save_button.clicked.connect(self.save_theme)
        buttons.addWidget(self.save_button)
        layout.addLayout(buttons)
        layout.addStretch()

        self.reload_existing()
        self.start_new_theme()

    # ------------------------------------------------------------------
    # Existing themes
    # ------------------------------------------------------------------

    def reload_existing(self) -> None:
        current = self.editing_theme
        self._loading_combo = True
        self.existing_combo.clear()
        self.existing_combo.addItem("New theme", None)

        for theme_type in ("light", "dark"):
            for theme in list_themes(theme_type):
                self.existing_combo.addItem(
                    f"{theme_type.capitalize()} · {theme.name}",
                    (theme_type, theme.filename),
                )

        if current is not None:
            target = (current[1], current[0])
            for index in range(self.existing_combo.count()):
                if self.existing_combo.itemData(index) == target:
                    self.existing_combo.setCurrentIndex(index)
                    break
            else:
                self.existing_combo.setCurrentIndex(0)

        self._loading_combo = False

    def _find_combo_item(self, data) -> int:
        for index in range(self.existing_combo.count()):
            if self.existing_combo.itemData(index) == data:
                return index
        return -1

    def _select_combo_data(self, data) -> None:
        self._loading_combo = True
        index = self._find_combo_item(data)
        self.existing_combo.setCurrentIndex(index if index >= 0 else 0)
        self._loading_combo = False

    def _on_existing_changed(self, index: int) -> None:
        if self._loading_combo or index < 0:
            return
        data = self.existing_combo.itemData(index)
        if data is None:
            self.start_new_theme()
        else:
            theme_type, filename = data
            self.load_theme(theme_type, filename)

    def load_theme(self, theme_type: str, filename: str) -> None:
        path = THEMES_DIR / theme_type / filename
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError as error:
            self.main_window.show_status(f"Could not open theme: {error}")
            return

        self._reset_colors()
        for key, value in parse_css_colors(text).items():
            button = self.color_buttons.get(f"--{key}")
            if button is None:
                continue
            color = qcolor_from_css(value, "")
            if color.isValid():
                button.set_color(color)

        if EXTRA_CSS_MARKER in text:
            extra_css = text.split(EXTRA_CSS_MARKER, 1)[1].lstrip("\n")
        else:
            extra_css = ""
        self.css_editor.setPlainText(extra_css)

        self.name_edit.setText(filename.removesuffix(".css"))
        self._set_type(theme_type)
        self.editing_theme = (filename, theme_type, path)
        self._select_combo_data((theme_type, filename))
        self._update_save_state()

    # ------------------------------------------------------------------
    # New theme
    # ------------------------------------------------------------------

    def start_new_theme(self, *_args) -> None:
        self.editing_theme = None
        self.name_edit.clear()
        self.css_editor.clear()
        self._reset_colors()
        self._set_type(self.main_window.current_type)
        self._select_combo_data(None)
        self._update_save_state()

    def _reset_colors(self) -> None:
        for variable, default in DEFAULT_COLORS.items():
            button = self.color_buttons.get(variable)
            if button is not None:
                button.set_color(default)

    def _set_type(self, theme_type: str) -> None:
        if theme_type == "dark":
            self.dark_radio.setChecked(True)
        else:
            self.light_radio.setChecked(True)

    def _update_save_state(self, *_args) -> None:
        self.save_button.setEnabled(bool(self.name_edit.text().strip()))

    # ------------------------------------------------------------------
    # Save
    # ------------------------------------------------------------------

    def save_theme(self, *_args) -> None:
        name = self.name_edit.text().strip()
        if not name:
            return

        theme_type = "dark" if self.dark_radio.isChecked() else "light"
        filename = f"{name.replace('/', '-')}.css"
        target_dir = THEMES_DIR / theme_type
        target_dir.mkdir(parents=True, exist_ok=True)
        target = target_dir / filename

        old = self.editing_theme
        old_active = False
        if old is not None:
            old_filename, old_type, old_path = old
            old_active = (
                self.main_window.prefs.get(f"{old_type}-theme") == old_filename
            )
            if old_path != target:
                try:
                    old_path.unlink()
                except OSError:
                    pass

        new_active = (
            self.main_window.prefs.get(f"{theme_type}-theme") == filename
        )

        try:
            template = (TEMPLATE_DIR / "custom-template.css").read_text(
                encoding="utf-8"
            )
            for variable, button in self.color_buttons.items():
                template = template.replace(
                    f"var({variable})", button.color().name()
                )

            extra_css = self.css_editor.toPlainText().rstrip()
            content = (
                template.rstrip()
                + "\n\n"
                + EXTRA_CSS_MARKER
                + "\n"
                + extra_css
                + "\n"
            )

            # Never write through a bundled theme symlink.
            if target.is_symlink():
                target.unlink()
            target.write_text(content, encoding="utf-8")
        except OSError as error:
            self.main_window.show_status(f"Could not save theme: {error}")
            return

        if old_active and old is not None and old[1] != theme_type:
            self.main_window.prefs.set(f"{old[1]}-theme", "default")

        if old_active or new_active:
            self.main_window.prefs.set(f"{theme_type}-theme", filename)

        self.editing_theme = (filename, theme_type, target)
        self.main_window.theme_page.reload_themes()
        self.reload_existing()
        self._select_combo_data((theme_type, filename))

        if old_active or new_active:
            self.main_window.theme_page.set_active(theme_type, filename)

        self.main_window.show_status(f"{name} has been saved")

        if theme_type == self.main_window.current_type and (old_active or new_active):
            self.main_window.apply_current()
        elif (
            old_active
            and old is not None
            and old[1] == self.main_window.current_type
            and old[1] != theme_type
        ):
            self.main_window.apply_current()

    # ------------------------------------------------------------------
    # Page lifecycle
    # ------------------------------------------------------------------

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self.reload_existing()
