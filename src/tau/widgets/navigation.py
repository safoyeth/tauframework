# -*- coding: utf-8 -*-
"""Виджеты Уровня 2 (Навигация): TauTabsWithBadges с реактивными бейджами от TauDataMediator."""

from __future__ import annotations

from typing import Dict, List, Optional, Tuple

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QHBoxLayout, QTabBar, QTabWidget, QVBoxLayout, QWidget

from tau.data_mediator.mediator import TauDataMediator
from tau.decorator.decorator import TauDecorator
from tau.decorator.theme_engine import TauThemeEngine
from tau.foundation.icons import TauIconEngine
from tau.widgets.atoms import TauBadge


class TauTabsWithBadges(QTabWidget):
    """Панель вкладок с произвольным числом кастомизируемых ``TauBadge`` на каждой вкладке.

    Бейджи могут располагаться горизонтально или вертикально (в столбик) и
    привязываться напрямую к ``TauDataMediator`` (``FluxMonad``, ``pandas``, списки).

    Args:
        parent: Родительский виджет.
        badge_layout: Расположение бейджей внутри вкладки (``horizontal`` или ``vertical``).
    """

    def __init__(self, parent: Optional[QWidget] = None, *, badge_layout: str = "horizontal") -> None:
        super().__init__(parent)
        self._badge_layout = badge_layout
        self._tab_badges: Dict[int, Dict[str, TauBadge]] = {}
        self._tab_icons: Dict[int, str] = {}
        TauThemeEngine.instance().theme_changed.connect(self._refresh_tab_icons)
        TauDecorator.decorate(self, component="TauTabsWithBadges")

    def add_tau_tab(
        self,
        widget: QWidget,
        title: str,
        *,
        icon_name: str = "",
    ) -> int:
        """Добавляет вкладку с опциональной иконкой ``qtawesome`` и возвращает её индекс."""
        idx = self.addTab(widget, title)
        if icon_name:
            self._tab_icons[idx] = icon_name
            self._refresh_tab_icons()
        return idx

    def _refresh_tab_icons(self, _theme=None) -> None:
        color = TauThemeEngine.instance().current_theme.colors.accent
        for idx, ic_name in self._tab_icons.items():
            if 0 <= idx < self.count():
                self.setTabIcon(idx, TauIconEngine.instance().icon(ic_name, color))

    def set_tab_badges(
        self,
        tab_index: int,
        specs: List[Tuple[str, int | str, str, str]],
        *,
        hide_zero: bool = True,
    ) -> Dict[str, TauBadge]:
        """Создаёт и размещает набор бейджей в правой части указанной вкладки.

        Args:
            tab_index: Индекс вкладки.
            specs: Список кортежей ``(badge_id, initial_value, variant, shape)``.
            hide_zero: Скрывать ли бейджи при нулевом значении.

        Returns:
            Словарь созданных ``TauBadge`` по их ``badge_id``.
        """
        holder = QWidget(self.tabBar())
        lay = QVBoxLayout(holder) if self._badge_layout == "vertical" else QHBoxLayout(holder)
        lay.setContentsMargins(4, 1, 2, 1)
        lay.setSpacing(3)

        created: Dict[str, TauBadge] = {}
        for bid, val, variant, shape in specs:
            b = TauBadge(val, holder, variant=variant, shape=shape, hide_zero=hide_zero)
            lay.addWidget(b, 0, Qt.AlignmentFlag.AlignCenter)
            created[bid] = b

        self.tabBar().setTabButton(tab_index, QTabBar.ButtonPosition.RightSide, holder)
        self._tab_badges[tab_index] = created
        return created

    def attach_mediator_badges(
        self,
        tab_index: int,
        mediator: TauDataMediator,
        badge_specs: List[Tuple[str, str, str]],
        *,
        hide_zero: bool = True,
    ) -> Dict[str, TauBadge]:
        """Создаёт бейджи на вкладке и привязывает каждый к правилу ``TauDataMediator``.

        Args:
            tab_index: Индекс вкладки.
            mediator: Источник данных ``TauDataMediator``.
            badge_specs: Список кортежей ``(badge_id, variant, shape)``.
            hide_zero: Скрывать ли нулевые бейджи.

        Returns:
            Словарь привязанных ``TauBadge``.
        """
        init_specs = [(bid, mediator.badge_values.get(bid, 0), var, shp) for bid, var, shp in badge_specs]
        created = self.set_tab_badges(tab_index, init_specs, hide_zero=hide_zero)
        for bid, badge in created.items():
            badge.bind_to_mediator(mediator, bid)
        return created

    def tab_badge(self, tab_index: int, badge_id: str) -> Optional[TauBadge]:
        """Возвращает виджет ``TauBadge`` по индексу вкладки и идентификатору."""
        return self._tab_badges.get(tab_index, {}).get(badge_id)
