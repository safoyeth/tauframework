# -*- coding: utf-8 -*-
"""TauDataMediator — связывает потоки данных (FluxMonad, pandas, списки) с UI-виджетами и бейджами."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Dict, Iterable, List, Optional

from PyQt6.QtCore import QObject, pyqtSignal


@dataclass
class TauBadgeBinding:
    """Декларативное правило вычисления бейджа (например, для TauTabsWithBadges)."""

    badge_id: str
    evaluator: Callable[[Any], int]
    variant: str = "accent"  # accent | error | warning | success | info
    shape: str = "pill"      # pill | circle | dot
    hide_zero: bool = True
    tooltip: str = ""


class TauDataMediator(QObject):
    """Реактивный медиатор данных: принимает списки, FluxMonad, pandas.DataFrame и уведомляет подписчиков."""

    data_updated = pyqtSignal(object)          # raw source
    badges_updated = pyqtSignal(dict)          # {badge_id: int}

    def __init__(self, source: Any = None, parent: Optional[QObject] = None) -> None:
        super().__init__(parent)
        self._source: Any = source
        self._badge_bindings: Dict[str, TauBadgeBinding] = {}
        self._last_badge_values: Dict[str, int] = {}

    @property
    def source(self) -> Any:
        return self._source

    def set_source(self, source: Any) -> None:
        """Устанавливает новый источник данных и пересчитывает все привязанные бейджи.

        Args:
            source: ``FluxMonad``, ``pandas.DataFrame``, список словарей или произвольная коллекция.
        """
        self._source = source
        self.data_updated.emit(source)
        self.recompute_badges()

    def bind_badge(self, binding: TauBadgeBinding) -> None:
        """Регистрирует правило расчёта бейджа и немедленно вычисляет его значение.

        Args:
            binding: Описание бейджа (идентификатор, функция-вычислитель, вариант и форма).
        """
        self._badge_bindings[binding.badge_id] = binding
        self.recompute_badges()

    def unbind_badge(self, badge_id: str) -> None:
        self._badge_bindings.pop(badge_id, None)
        self._last_badge_values.pop(badge_id, None)
        self.badges_updated.emit(dict(self._last_badge_values))

    def to_records(self) -> List[Dict[str, Any]]:
        """Нормализует источник (FluxMonad, pandas.DataFrame, list[dict]) в список записей."""
        src = self._source
        if src is None:
            return []
        # pandas DataFrame
        if hasattr(src, "to_dict") and callable(src.to_dict):
            try:
                return list(src.to_dict(orient="records"))
            except TypeError:
                pass
        # FluxMonad (поддерживает итерацию или .collect())
        if hasattr(src, "collect") and callable(src.collect):
            return list(src.collect())
        if isinstance(src, Iterable) and not isinstance(src, (str, bytes, dict)):
            return list(src)
        return []

    def recompute_badges(self) -> Dict[str, int]:
        results: Dict[str, int] = {}
        for bid, binding in self._badge_bindings.items():
            try:
                val = int(binding.evaluator(self._source))
            except Exception:
                val = 0
            results[bid] = val
        self._last_badge_values = results
        self.badges_updated.emit(dict(results))
        return results

    @property
    def badge_values(self) -> Dict[str, int]:
        return dict(self._last_badge_values)
