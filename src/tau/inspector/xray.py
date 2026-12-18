# -*- coding: utf-8 -*-
"""TauInspector.xray — живой DevTools-рентген виджетов Tau."""

from __future__ import annotations

from typing import Any, Dict, List
from PyQt6.QtWidgets import QWidget


class TauXRay:
    """Снимает диагностический слепок виджета (класс, свойства Tau, геометрия, дочернее дерево)."""

    @staticmethod
    def snapshot(widget: QWidget) -> Dict[str, Any]:
        tau_props = {}
        for pname in ("tauComponent", "tauVariant", "tauShape", "tauSize", "tauDesignSystem", "tauSurface", "tauRole"):
            val = widget.property(pname)
            if val is not None:
                tau_props[pname] = val
        return {
            "class": widget.__class__.__name__,
            "object_name": widget.objectName(),
            "geometry": (widget.x(), widget.y(), widget.width(), widget.height()),
            "visible": widget.isVisible(),
            "enabled": widget.isEnabled(),
            "tau_properties": tau_props,
            "children_count": len(widget.findChildren(QWidget)),
        }

    @classmethod
    def tree_summary(cls, root: QWidget, max_depth: int = 4) -> List[str]:
        lines: List[str] = []

        def _walk(w: QWidget, depth: int) -> None:
            if depth > max_depth:
                return
            comp = w.property("tauComponent") or w.__class__.__name__
            var = w.property("tauVariant")
            suffix = f" [variant={var}]" if var else ""
            lines.append(f"{'  ' * depth}- {comp}{suffix} ({w.width()}x{w.height()})")
            for ch in w.children():
                if isinstance(ch, QWidget):
                    _walk(ch, depth + 1)

        _walk(root, 0)
        return lines
