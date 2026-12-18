# -*- coding: utf-8 -*-
"""Типографика и реестр шрифтов Tau (Уровень 0)."""

from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Optional

from pydantic import BaseModel, Field
from PyQt6.QtGui import QFont, QFontDatabase


class TauTypographyRole(BaseModel):
    """Параметры одной роли типографики (display, h1..h4, body1, caption, mono...)."""

    name: str
    size_pt: int = Field(default=10, ge=6, le=96)
    weight: int = Field(default=400, ge=100, le=900)
    letter_spacing: float = Field(default=0.0, ge=-2.0, le=10.0)
    line_height: float = Field(default=1.35, ge=0.8, le=3.0)
    uppercase: bool = False
    monospace: bool = False

    def to_qfont(self, family: str, mono_family: str = "JetBrains Mono") -> QFont:
        """Создаёт объект ``QFont`` для данной роли типографики.

        Args:
            family: Основное семейство шрифта (пропорциональное).
            mono_family: Семейство моноширинного шрифта для роли ``mono``.

        Returns:
            Сконфигурированный экземпляр ``QFont`` с размером, весом и трекингом.
        """
        f = QFont(mono_family if self.monospace else family, self.size_pt)
        f.setWeight(self._map_qt_weight(self.weight))
        if self.letter_spacing:
            f.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, self.letter_spacing)
        return f

    @staticmethod
    def _map_qt_weight(weight: int) -> QFont.Weight:
        if weight <= 200:
            return QFont.Weight.ExtraLight
        if weight <= 300:
            return QFont.Weight.Light
        if weight <= 450:
            return QFont.Weight.Normal
        if weight <= 550:
            return QFont.Weight.Medium
        if weight <= 650:
            return QFont.Weight.DemiBold
        if weight <= 750:
            return QFont.Weight.Bold
        return QFont.Weight.ExtraBold


class TauTypographyScale(BaseModel):
    """Полная шкала типографики дизайн-системы."""

    font_family: str = "Inter"
    fallback_families: List[str] = Field(
        default_factory=lambda: ["Segoe UI", "Ubuntu", "Noto Sans", "Sans Serif"]
    )
    mono_family: str = "JetBrains Mono"
    mono_fallbacks: List[str] = Field(
        default_factory=lambda: ["Fira Code", "Cascadia Code", "DejaVu Sans Mono", "Monospace"]
    )
    roles: Dict[str, TauTypographyRole] = Field(
        default_factory=lambda: {
            "display": TauTypographyRole(name="display", size_pt=24, weight=700, letter_spacing=-0.4, line_height=1.2),
            "h1": TauTypographyRole(name="h1", size_pt=18, weight=700, letter_spacing=-0.2, line_height=1.25),
            "h2": TauTypographyRole(name="h2", size_pt=15, weight=600, line_height=1.3),
            "h3": TauTypographyRole(name="h3", size_pt=13, weight=600, line_height=1.35),
            "subtitle": TauTypographyRole(name="subtitle", size_pt=11, weight=500, line_height=1.35),
            "body1": TauTypographyRole(name="body1", size_pt=10, weight=400, line_height=1.45),
            "body2": TauTypographyRole(name="body2", size_pt=9, weight=400, line_height=1.4),
            "button": TauTypographyRole(name="button", size_pt=10, weight=600, letter_spacing=0.2, line_height=1.2),
            "caption": TauTypographyRole(name="caption", size_pt=8, weight=400, line_height=1.3),
            "overline": TauTypographyRole(name="overline", size_pt=8, weight=600, letter_spacing=0.8, uppercase=True),
            "mono": TauTypographyRole(name="mono", size_pt=9, weight=400, monospace=True, line_height=1.4),
        }
    )

    def resolve_family(self, available: Optional[List[str]] = None) -> str:
        avail = set(available) if available is not None else set(TauFontRegistry.instance().available_families())
        for fam in [self.font_family, *self.fallback_families]:
            if fam in avail:
                return fam
        return self.font_family

    def resolve_mono_family(self, available: Optional[List[str]] = None) -> str:
        avail = set(available) if available is not None else set(TauFontRegistry.instance().available_families())
        for fam in [self.mono_family, *self.mono_fallbacks]:
            if fam in avail:
                return fam
        return self.mono_family

    def qfont(self, role_name: str = "body1") -> QFont:
        role = self.roles.get(role_name) or self.roles["body1"]
        return role.to_qfont(self.resolve_family(), self.resolve_mono_family())


class TauFontRegistry:
    """Синглтон-реестр пользовательских и системных шрифтов (.ttf / .otf)."""

    _instance: Optional["TauFontRegistry"] = None

    def __init__(self) -> None:
        self._loaded_files: Dict[str, List[str]] = {}

    @classmethod
    def instance(cls) -> "TauFontRegistry":
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def register_font_file(self, path: Path | str) -> List[str]:
        """Регистрирует файл шрифта (``.ttf`` или ``.otf``) в ``QFontDatabase``.

        Повторная регистрация того же файла возвращает кэшированный список семейств.

        Args:
            path: Путь к файлу шрифта на диске.

        Returns:
            Список зарегистрированных имён семейств шрифтов (пустой при ошибке).
        """
        p = Path(path)
        if not p.exists():
            return []
        key = str(p.resolve())
        if key in self._loaded_files:
            return list(self._loaded_files[key])
        font_id = QFontDatabase.addApplicationFont(key)
        if font_id < 0:
            return []
        fams = list(QFontDatabase.applicationFontFamilies(font_id))
        self._loaded_files[key] = fams
        return fams

    def register_font_dir(self, directory: Path | str) -> Dict[str, List[str]]:
        d = Path(directory)
        loaded: Dict[str, List[str]] = {}
        if not d.is_dir():
            return loaded
        for ext in ("*.ttf", "*.otf"):
            for f in sorted(d.glob(ext)):
                fams = self.register_font_file(f)
                if fams:
                    loaded[f.name] = fams
        return loaded

    def available_families(self) -> List[str]:
        try:
            return list(QFontDatabase.families())
        except Exception:
            return ["Sans Serif", "Monospace"]

    def loaded_custom_fonts(self) -> Dict[str, List[str]]:
        return dict(self._loaded_files)
