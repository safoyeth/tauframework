# -*- coding: utf-8 -*-
"""Слой 4 — TauOrchestrator: управление состояниями и сигналами (чистый object-миксин)."""

from __future__ import annotations

from typing import Any, Callable, Dict, List


class TauOrchestrator:
    """Базовый миксин оркестрации состояний (наследуется от object — безопасен для PyQt6 MRO)."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        self._tau_states: Dict[str, Any] = {}
        self._tau_state_listeners: Dict[str, List[Callable[[Any], None]]] = {}
        super().__init__(*args, **kwargs)

    def set_tau_state(self, key: str, value: Any) -> None:
        old = self._tau_states.get(key)
        if old == value:
            return
        self._tau_states[key] = value
        for cb in list(self._tau_state_listeners.get(key, [])):
            cb(value)

    def get_tau_state(self, key: str, default: Any = None) -> Any:
        return self._tau_states.get(key, default)

    def on_tau_state(self, key: str, callback: Callable[[Any], None]) -> None:
        self._tau_state_listeners.setdefault(key, []).append(callback)
