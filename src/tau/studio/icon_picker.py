# -*- coding: utf-8 -*-
"""TauIconPickerDialog — визуальный выбор иконок из QtAwesome, QStyle.StandardPixmap и локальных файлов."""

from __future__ import annotations

from typing import Optional

from PyQt6.QtCore import QSize, Qt
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import (
    QDialog,
    QFileDialog,
    QHBoxLayout,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QStyle,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from tau.decorator.theme_engine import TauThemeEngine
from tau.foundation.icons import TauIconEngine


POPULAR_QTA_ICONS = [
    "fa5s.plus", "fa5s.minus", "fa5s.times", "fa5s.check", "fa5s.check-circle",
    "fa5s.save", "fa5s.edit", "fa5s.trash", "fa5s.search", "fa5s.cog",
    "fa5s.play", "fa5s.pause", "fa5s.stop", "fa5s.sync", "fa5s.redo",
    "fa5s.home", "fa5s.star", "fa5s.heart", "fa5s.bell", "fa5s.envelope",
    "fa5s.lock", "fa5s.unlock", "fa5s.eye", "fa5s.eye-slash", "fa5s.user",
    "fa5s.users", "fa5s.folder", "fa5s.file", "fa5s.download", "fa5s.upload",
    "fa5s.share-alt", "fa5s.link", "fa5s.external-link-alt", "fa5s.filter", "fa5s.sliders-h",
    "fa5s.palette", "fa5s.font", "fa5s.volume-up", "fa5s.volume-mute", "fa5s.bolt",
    "fa5s.cube", "fa5s.cubes", "fa5s.layer-group", "fa5s.magic", "fa5s.bug",
    "fa5s.info-circle", "fa5s.exclamation-triangle", "fa5s.times-circle", "fa5s.question-circle", "fa5s.code",
    "fa5s.arrow-left", "fa5s.arrow-right", "fa5s.arrow-up", "fa5s.arrow-down", "fa5s.bars",
    "fa5s.compress-alt", "fa5s.expand-alt", "fa5s.calendar-alt", "fa5s.clock", "fa5s.stethoscope",
]

STANDARD_QT_PIXMAPS = [
    "SP_DialogOkButton", "SP_DialogCancelButton", "SP_DialogApplyButton", "SP_DialogCloseButton",
    "SP_DialogSaveButton", "SP_DialogOpenButton", "SP_DialogResetButton", "SP_DialogHelpButton",
    "SP_DirIcon", "SP_DirOpenIcon", "SP_FileIcon", "SP_TrashIcon",
    "SP_BrowserReload", "SP_BrowserStop", "SP_ArrowBack", "SP_ArrowForward",
    "SP_ArrowUp", "SP_ArrowDown", "SP_MediaPlay", "SP_MediaPause", "SP_MediaStop",
    "SP_MessageBoxInformation", "SP_MessageBoxWarning", "SP_MessageBoxCritical", "SP_MessageBoxQuestion",
    "SP_ComputerIcon", "SP_DriveHDIcon", "SP_TitleBarMenuButton",
]


def resolve_tau_icon(widget: QWidget, spec: str, color: str) -> QIcon:
    """Универсальный резолвер иконки: ``fa5s.*`` (QtAwesome), ``qt:SP_*`` (Qt) или путь к ``.svg/.png``."""
    s = (spec or "").strip()
    if not s:
        return QIcon()
    if s.startswith("qt:"):
        sp = getattr(QStyle.StandardPixmap, s[3:], None)
        if sp is not None and widget.style() is not None:
            return widget.style().standardIcon(sp)
        return QIcon()
    if s.lower().endswith((".svg", ".png", ".ico", ".jpg")):
        return QIcon(s)
    return TauIconEngine.instance().icon(s, color)


class TauIconPickerDialog(QDialog):
    """Диалог выбора иконки из QtAwesome, стандартных иконок Qt или локального файла."""

    def __init__(self, current_icon: str = "", parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Выбор иконки (QtAwesome / Qt Standard / Файл)")
        self.resize(620, 480)
        self.selected_icon: str = current_icon

        root = QVBoxLayout(self)
        self.search_edit = QLineEdit(self)
        self.search_edit.setPlaceholderText("Фильтр по имени иконки (например: plus, save, arrow, SP_Dir)...")
        self.search_edit.textChanged.connect(self._filter_lists)
        root.addWidget(self.search_edit)

        self.tabs = QTabWidget(self)
        self.qta_list = self._make_icon_grid()
        self.qt_list = self._make_icon_grid()
        self.tabs.addTab(self.qta_list, "QtAwesome (fa5s)")
        self.tabs.addTab(self.qt_list, "Стандартные Qt (QStyle)")
        root.addWidget(self.tabs, 1)

        self._populate()

        btn_row = QHBoxLayout()
        btn_file = QPushButton("Выбрать файл (.svg / .png)...", self)
        btn_file.clicked.connect(self._pick_file)
        btn_clear = QPushButton("Без иконки", self)
        btn_clear.clicked.connect(self._clear_icon)
        btn_ok = QPushButton("Выбрать", self)
        btn_ok.clicked.connect(self.accept)
        btn_cancel = QPushButton("Отмена", self)
        btn_cancel.clicked.connect(self.reject)
        btn_row.addWidget(btn_file)
        btn_row.addWidget(btn_clear)
        btn_row.addStretch()
        btn_row.addWidget(btn_ok)
        btn_row.addWidget(btn_cancel)
        root.addLayout(btn_row)

    def _make_icon_grid(self) -> QListWidget:
        lw = QListWidget(self)
        lw.setViewMode(QListWidget.ViewMode.IconMode)
        lw.setIconSize(QSize(26, 26))
        lw.setGridSize(QSize(112, 68))
        lw.setResizeMode(QListWidget.ResizeMode.Adjust)
        lw.setWordWrap(True)
        lw.itemClicked.connect(self._on_item_selected)
        lw.itemDoubleClicked.connect(lambda it: (self._on_item_selected(it), self.accept()))
        return lw

    def _populate(self) -> None:
        c = TauThemeEngine.instance().current_theme.colors.text
        for name in POPULAR_QTA_ICONS:
            it = QListWidgetItem(TauIconEngine.instance().icon(name, c), name.replace("fa5s.", ""))
            it.setData(Qt.ItemDataRole.UserRole, name)
            self.qta_list.addItem(it)

        for sp_name in STANDARD_QT_PIXMAPS:
            sp = getattr(QStyle.StandardPixmap, sp_name, None)
            if sp is None:
                continue
            ic = self.style().standardIcon(sp)
            it = QListWidgetItem(ic, sp_name.replace("SP_", ""))
            it.setData(Qt.ItemDataRole.UserRole, f"qt:{sp_name}")
            self.qt_list.addItem(it)

    def _filter_lists(self, query: str) -> None:
        q = query.strip().lower()
        for lw in (self.qta_list, self.qt_list):
            for i in range(lw.count()):
                it = lw.item(i)
                full = str(it.data(Qt.ItemDataRole.UserRole) or "").lower()
                it.setHidden(bool(q) and q not in full and q not in it.text().lower())

    def _on_item_selected(self, item: QListWidgetItem) -> None:
        self.selected_icon = str(item.data(Qt.ItemDataRole.UserRole) or "")

    def _pick_file(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Выберите файл иконки", "", "Icons (*.svg *.png *.ico)")
        if path:
            self.selected_icon = path
            self.accept()

    def _clear_icon(self) -> None:
        self.selected_icon = ""
        self.accept()
