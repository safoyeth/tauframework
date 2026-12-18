# -*- coding: utf-8 -*-
"""Кэшированный движок иконок Tau (QtAwesome + SVG с перекрашиванием по токену)."""

from __future__ import annotations

from typing import Dict, Optional, Tuple
from PyQt6.QtGui import QIcon

try:
    import qtawesome as qta
except Exception:  # pragma: no cover
    qta = None  # type: ignore


class TauIconEngine:
    """Единый кэш иконок (icon_name, color, size) — ускоряет переключение тем."""

    _instance: Optional["TauIconEngine"] = None

    def __init__(self) -> None:
        self._cache: Dict[Tuple[str, str], QIcon] = {}

    @classmethod
    def instance(cls) -> "TauIconEngine":
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def icon(self, name: str, color: str = "#3B82F6") -> QIcon:
        key = (name, color)
        if key in self._cache:
            return self._cache[key]
        if qta is not None and name:
            try:
                ic = qta.icon(name, color=color)
                self._cache[key] = ic
                return ic
            except Exception:
                pass
        return QIcon()

    def clear_cache(self) -> None:
        self._cache.clear()
