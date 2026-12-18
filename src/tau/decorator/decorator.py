# -*- coding: utf-8 -*-
"""TauDecorator — присваивает виджетам дизайн-свойства без конфликтов PyQt6/SIP."""

from __future__ import annotations

from typing import Optional
from PyQt6.QtWidgets import QWidget


class TauDecorator:
    """Хелпер/декоратор визуальных свойств виджета через Qt dynamic properties."""

    @staticmethod
    def decorate(
        widget: QWidget,
        *,
        component: Optional[str] = None,
        variant: Optional[str] = None,
        shape: Optional[str] = None,
        size: Optional[str] = None,
        design_system: Optional[str] = None,
    ) -> QWidget:
        """Назначает виджету динамические свойства Tau и выполняет ``polish`` стиля.

        Args:
            widget: Целевой виджет Qt.
            component: Имя компонента для покомпонентных переопределений темы.
            variant: Семантический вариант (``default``, ``accent``, ``success``, ``warning``, ``error``, ``info``).
            shape: Форма (``rect``, ``pill``, ``square``, ``round``).
            size: Размер (``xs``, ``sm``, ``md``, ``lg``).
            design_system: Явное переопределение дизайн-системы для виджета.

        Returns:
            Тот же виджет для удобной цепочки вызовов.
        """
        if component is not None:
            widget.setProperty("tauComponent", component)
        if variant is not None:
            widget.setProperty("tauVariant", variant)
        if shape is not None:
            widget.setProperty("tauShape", shape)
        if size is not None:
            widget.setProperty("tauSize", size)
        if design_system is not None:
            widget.setProperty("tauDesignSystem", design_system)
        style = widget.style()
        if style is not None:
            style.unpolish(widget)
            style.polish(widget)
        widget.update()
        return widget
