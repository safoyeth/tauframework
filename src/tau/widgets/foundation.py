# -*- coding: utf-8 -*-
"""Виджеты Уровня 0 (Фундамент): TauSurface, TauLabel, TauDivider."""

from __future__ import annotations

from typing import Optional
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QFrame, QLabel, QWidget

from tau.decorator.decorator import TauDecorator
from tau.decorator.theme_engine import TauThemeEngine


class TauSurface(QFrame):
    """Базовая поверхность (контейнер) с поддержкой elevation и дизайн-системы."""

    def __init__(
        self,
        parent: Optional[QWidget] = None,
        *,
        elevation: str = "flat",  # flat | elevated
    ) -> None:
        super().__init__(parent)
        self.setProperty("tauSurface", "true")
        self.setProperty("tauElevation", elevation)
        TauDecorator.decorate(self, component="TauSurface")


class TauLabel(QLabel):
    """Типографический лейбл, привязанный к шкале TauTypographyScale."""

    def __init__(
        self,
        text: str = "",
        parent: Optional[QWidget] = None,
        *,
        role: str = "body1",
        muted: bool = False,
    ) -> None:
        super().__init__(text, parent)
        self._tau_role = role
        self._muted = muted
        if muted:
            self.setProperty("tauRole", "muted")
        self._apply_typography()
        TauThemeEngine.instance().theme_changed.connect(self._on_theme_changed)

    def set_typography_role(self, role: str) -> None:
        self._tau_role = role
        self._apply_typography()

    def _on_theme_changed(self, _theme) -> None:
        self._apply_typography()

    def _apply_typography(self) -> None:
        scale = TauThemeEngine.instance().current_theme.typography
        role_spec = scale.roles.get(self._tau_role) or scale.roles["body1"]
        self.setFont(scale.qfont(self._tau_role))
        if role_spec.monospace:
            self.setProperty("tauMono", "true")
        if role_spec.uppercase and self.text():
            self.setText(self.text().upper())


class TauDivider(QFrame):
    """Разделительная линия (горизонтальная или вертикальная)."""

    def __init__(
        self,
        parent: Optional[QWidget] = None,
        *,
        orientation: Qt.Orientation = Qt.Orientation.Horizontal,
    ) -> None:
        super().__init__(parent)
        self.setProperty("tauDivider", "true")
        if orientation == Qt.Orientation.Horizontal:
            self.setFixedHeight(1)
        else:
            self.setFixedWidth(1)
