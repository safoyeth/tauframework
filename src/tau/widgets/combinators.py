# -*- coding: utf-8 -*-
"""Первые демонстрационные комбинаторы Tau: TauButtonPanel (оркестрация сворачивания со звуком)."""

from __future__ import annotations

from typing import List, Optional, Tuple

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import QHBoxLayout, QWidget

from tau.combinator.combinator import TauCombinator
from tau.decorator.decorator import TauDecorator
from tau.widgets.atoms import TauButton, TauIconButton


class TauButtonPanel(TauCombinator):
    """Комбинатор-панель: набор кнопок слева + кнопка-триггер справа, сворачивающая их в квадратные иконки.

    Демонстрирует совместную работу всех слоёв: ``TauDecorator`` (форма/цвет),
    ``TauAnimator`` (эффекты кнопок), ``TauCompositor`` (звуки ``collapse``/``expand``),
    ``TauOrchestrator`` (состояние ``expanded``) и ``TauCombinator`` (регистрация слотов).

    Signals:
        action_triggered(str): Испускается при клике на одну из основных кнопок (передаёт её текст).
        expanded_changed(bool): Испускается при сворачивании/разворачивании панели.
    """

    action_triggered = pyqtSignal(str)
    expanded_changed = pyqtSignal(bool)

    def __init__(
        self,
        actions: Optional[List[Tuple[str, str]]] = None,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self.setProperty("tauSurface", "true")
        self.set_tau_state("expanded", True)

        lay = QHBoxLayout(self)
        lay.setContentsMargins(10, 8, 10, 8)
        lay.setSpacing(8)

        items = actions or [
            ("Сохранить", "fa5s.save"),
            ("Изменить", "fa5s.edit"),
            ("Поделиться", "fa5s.share-alt"),
        ]
        self.buttons: List[TauButton] = []
        for idx, (label, icon) in enumerate(items):
            btn = TauButton(label, self, icon_name=icon, variant="default", sound="click")
            btn.clicked.connect(lambda _chk=False, t=label: self.action_triggered.emit(t))
            self.register_slot(f"btn_{idx}", btn)
            self.buttons.append(btn)
            lay.addWidget(btn)

        lay.addStretch()

        self.toggle_btn = TauIconButton(
            "fa5s.compress-alt",
            self,
            active_icon_name="fa5s.expand-alt",
            tooltip="Свернуть / развернуть кнопки",
            variant="accent",
            shape="square",
            sound="",
        )
        self.toggle_btn.clicked.connect(self.toggle_expanded)
        self.register_slot("toggle_btn", self.toggle_btn)
        lay.addWidget(self.toggle_btn)
        TauDecorator.decorate(self, component="TauButtonPanel")

    def is_expanded(self) -> bool:
        """Возвращает ``True``, если кнопки панели отображаются с текстом."""
        return bool(self.get_tau_state("expanded", True))

    def toggle_expanded(self) -> None:
        """Переключает панель между полным режимом и компактным режимом (только иконки)."""
        new_expanded = not self.is_expanded()
        self.set_tau_state("expanded", new_expanded)
        self.toggle_btn.set_active(not new_expanded)
        self.play_tau_sound("expand" if new_expanded else "collapse")
        for btn in self.buttons:
            btn.set_icon_only(not new_expanded)
        self.expanded_changed.emit(new_expanded)
