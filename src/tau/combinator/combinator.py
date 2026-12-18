# -*- coding: utf-8 -*-
"""Слой 5 — TauCombinator: базовая композиция дочерних виджетов и правил оркестрации."""

from __future__ import annotations

from typing import Dict, Optional
from PyQt6.QtWidgets import QFrame, QWidget

from tau.compositor.sound_engine import TauCompositor
from tau.orchestrator.orchestrator import TauOrchestrator


class TauCombinator(TauOrchestrator, TauCompositor, QFrame):
    """Базовый контейнер-комбинатор: хранит именованные слоты-дети и координирует их."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._tau_children: Dict[str, QWidget] = {}
        self.setProperty("tauComponent", self.__class__.__name__)

    def register_slot(self, name: str, widget: QWidget) -> QWidget:
        self._tau_children[name] = widget
        return widget

    def slot(self, name: str) -> Optional[QWidget]:
        return self._tau_children.get(name)
