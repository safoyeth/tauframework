# -*- coding: utf-8 -*-
"""TauInspector.validator — проверка контрастности WCAG, тем и правил валидации полей."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import List, Optional, Tuple

from tau.foundation.tokens import TauThemeSpec


@dataclass
class ValidationIssue:
    severity: str  # "error" | "warning" | "info"
    field: str
    message: str


def _parse_hex_rgb(color: str) -> Optional[Tuple[int, int, int]]:
    s = (color or "").strip()
    m = re.fullmatch(r"#([0-9a-fA-F]{6})", s)
    if not m:
        return None
    h = m.group(1)
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def _rel_luminance(rgb: Tuple[int, int, int]) -> float:
    def _ch(v: int) -> float:
        x = v / 255.0
        return x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4
    r, g, b = rgb
    return 0.2126 * _ch(r) + 0.7152 * _ch(g) + 0.0722 * _ch(b)


def contrast_ratio(fg_hex: str, bg_hex: str) -> Optional[float]:
    """Возвращает коэффициент контрастности WCAG (1.0 .. 21.0) для пары #RRGGBB."""
    c1 = _parse_hex_rgb(fg_hex)
    c2 = _parse_hex_rgb(bg_hex)
    if c1 is None or c2 is None:
        return None
    l1 = _rel_luminance(c1)
    l2 = _rel_luminance(c2)
    hi, lo = max(l1, l2), min(l1, l2)
    return round((hi + 0.05) / (lo + 0.05), 2)


class TauValidator:
    """Подсистема валидации внутри TauInspector (WCAG тем + валидация полей ввода)."""

    @staticmethod
    def validate_theme(theme: TauThemeSpec) -> List[ValidationIssue]:
        issues: List[ValidationIssue] = []
        c = theme.colors

        pairs = [
            ("text/bg", c.text, c.bg, 4.5),
            ("text/surface", c.text, c.surface, 4.5),
            ("accent_text/accent", c.accent_text, c.accent, 4.5),
            ("text_muted/surface", c.text_muted, c.surface, 3.0),
        ]
        for label, fg, bg, min_ratio in pairs:
            ratio = contrast_ratio(fg, bg)
            if ratio is not None and ratio < min_ratio:
                issues.append(
                    ValidationIssue(
                        severity="warning",
                        field=label,
                        message=f"Низкий контраст {label}: {ratio}:1 (рекомендуется >= {min_ratio}:1 по WCAG AA)",
                    )
                )

        if not theme.id.strip():
            issues.append(ValidationIssue("error", "id", "ID темы не может быть пустым"))
        return issues

    @staticmethod
    def validate_regex(value: str, pattern: str, message: str = "Неверный формат") -> Optional[str]:
        if re.fullmatch(pattern, value or ""):
            return None
        return message
