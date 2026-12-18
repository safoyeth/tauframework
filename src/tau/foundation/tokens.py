# -*- coding: utf-8 -*-
"""Дизайн-токены, изолированные гайдлайны дизайн-систем и спецификация тем Tau."""

from __future__ import annotations

from typing import Any, Dict, Literal, Optional
from pydantic import BaseModel, Field

from tau.foundation.typography import TauTypographyScale

DesignSystemId = Literal["material3", "glass", "fluent2", "cupertino", "enterprise"]
ThemeMode = Literal["light", "dark"]


class TauColorTokens(BaseModel):
    """Семантическая палитра темы."""

    bg: str = "#F5F7FB"
    surface: str = "#FFFFFF"
    surface_elevated: str = "#EEF2F9"
    surface_hover: str = "#E6ECF7"
    text: str = "#161B26"
    text_muted: str = "#5F6B80"
    border: str = "#D5DCE8"
    accent: str = "#3B82F6"
    accent_hover: str = "#2563EB"
    accent_text: str = "#FFFFFF"
    success: str = "#16A34A"
    warning: str = "#D97706"
    error: str = "#DC2626"
    info: str = "#0284C7"


class TauGeometryTokens(BaseModel):
    """Геометрия, радиусы и плотность интерфейса."""

    radius_xs: int = 4
    radius_sm: int = 6
    radius_md: int = 10
    radius_lg: int = 16
    radius_pill: int = 999
    border_width: int = 1
    spacing_unit: int = 4
    control_height_sm: int = 28
    control_height_md: int = 36
    control_height_lg: int = 44


class TauDesignSystemSpec(BaseModel):
    """Изолированный гайдлайн дизайн-системы (не смешивает несовместимые парадигмы)."""

    id: str
    name: str
    description: str
    geometry: TauGeometryTokens = Field(default_factory=TauGeometryTokens)
    typography: TauTypographyScale = Field(default_factory=TauTypographyScale)
    uses_ripple: bool = False
    uses_translucent_surface: bool = False
    surface_opacity: float = Field(default=1.0, ge=0.35, le=1.0)
    uses_reveal_border: bool = False
    default_animation_ms: int = 180
    default_easing: str = "OutCubic"
    extra_qss: str = ""


class TauComponentOverride(BaseModel):
    """Покомпонентные переопределения в теме (для любого Tau-виджета)."""

    bg: Optional[str] = None
    fg: Optional[str] = None
    border: Optional[str] = None
    radius: Optional[int] = None
    height: Optional[int] = None
    animation: Optional[str] = None
    sound: Optional[str] = None
    extra: Dict[str, Any] = Field(default_factory=dict)


class TauThemeSpec(BaseModel):
    """Полная декларативная спецификация темы (.tautheme / JSON / YAML)."""

    id: str = "material3-light"
    name: str = "Material 3 Light"
    design_system: str = "material3"
    mode: ThemeMode = "light"
    colors: TauColorTokens = Field(default_factory=TauColorTokens)
    geometry: TauGeometryTokens = Field(default_factory=TauGeometryTokens)
    typography: TauTypographyScale = Field(default_factory=TauTypographyScale)
    components: Dict[str, TauComponentOverride] = Field(default_factory=dict)
    custom_qss: str = ""
    custom_css: str = ""
    animation_intensity: float = Field(default=1.0, ge=0.0, le=2.0)
    sounds_enabled: bool = True
    sound_volume: float = Field(default=0.5, ge=0.0, le=1.0)


BUILTIN_DESIGN_SYSTEMS: Dict[str, TauDesignSystemSpec] = {
    "material3": TauDesignSystemSpec(
        id="material3",
        name="Material 3 (MUI)",
        description="Выраженные скругления, tonal elevation, ripple-физика и floating labels.",
        geometry=TauGeometryTokens(radius_xs=4, radius_sm=8, radius_md=12, radius_lg=20, control_height_md=38),
        uses_ripple=True,
        default_animation_ms=200,
        default_easing="OutCubic",
    ),
    "glass": TauDesignSystemSpec(
        id="glass",
        name="Glass (Translucent)",
        description="Полупрозрачные стеклянные поверхности, тонкие световые рамки и мягкое свечение.",
        geometry=TauGeometryTokens(radius_xs=6, radius_sm=10, radius_md=14, radius_lg=22, control_height_md=36),
        uses_translucent_surface=True,
        surface_opacity=0.82,
        default_animation_ms=240,
        default_easing="OutQuart",
    ),
    "fluent2": TauDesignSystemSpec(
        id="fluent2",
        name="Fluent 2 (Windows 11)",
        description="Чёткая геометрия, reveal-рамки при наведении, аккуратная плотность.",
        geometry=TauGeometryTokens(radius_xs=3, radius_sm=5, radius_md=8, radius_lg=12, control_height_md=34),
        uses_reveal_border=True,
        default_animation_ms=160,
        default_easing="OutCubic",
    ),
    "cupertino": TauDesignSystemSpec(
        id="cupertino",
        name="Cupertino (macOS HIG)",
        description="Компактные пропорции, пружинные переходы и чистые сегментированные контролы.",
        geometry=TauGeometryTokens(radius_xs=4, radius_sm=6, radius_md=10, radius_lg=14, control_height_md=32),
        default_animation_ms=220,
        default_easing="OutBack",
    ),
    "enterprise": TauDesignSystemSpec(
        id="enterprise",
        name="Enterprise Compact",
        description="Плотная сетка для таблиц, форм и аналитики; минимальные отступы и мгновенный отклик.",
        geometry=TauGeometryTokens(radius_xs=2, radius_sm=4, radius_md=6, radius_lg=8, control_height_sm=24, control_height_md=30, control_height_lg=36),
        default_animation_ms=100,
        default_easing="Linear",
    ),
}


_LIGHT_COLORS = TauColorTokens()
_DARK_COLORS = TauColorTokens(
    bg="#12151C",
    surface="#1A1F2B",
    surface_elevated="#232A3A",
    surface_hover="#2B3447",
    text="#EEF2FA",
    text_muted="#9AA6BD",
    border="#2F394D",
    accent="#60A5FA",
    accent_hover="#3B82F6",
    accent_text="#0B1220",
    success="#22C55E",
    warning="#F59E0B",
    error="#F87171",
    info="#38BDF8",
)


def create_default_theme(design_system: str = "material3", mode: ThemeMode = "light") -> TauThemeSpec:
    """Создаёт базовую тему строго по гайдлайну выбранной дизайн-системы."""
    ds = BUILTIN_DESIGN_SYSTEMS.get(design_system, BUILTIN_DESIGN_SYSTEMS["material3"])
    colors = _DARK_COLORS.model_copy(deep=True) if mode == "dark" else _LIGHT_COLORS.model_copy(deep=True)
    if ds.id == "glass":
        if mode == "dark":
            colors.bg = "#0E1320"
            colors.surface = "rgba(28, 36, 54, 0.78)"
            colors.surface_elevated = "rgba(42, 54, 80, 0.84)"
            colors.border = "rgba(255, 255, 255, 0.16)"
        else:
            colors.bg = "#E8EFFB"
            colors.surface = "rgba(255, 255, 255, 0.78)"
            colors.surface_elevated = "rgba(255, 255, 255, 0.90)"
            colors.border = "rgba(15, 23, 42, 0.14)"
    return TauThemeSpec(
        id=f"{ds.id}-{mode}",
        name=f"{ds.name} ({'Тёмная' if mode == 'dark' else 'Светлая'})",
        design_system=ds.id,
        mode=mode,
        colors=colors,
        geometry=ds.geometry.model_copy(deep=True),
        typography=ds.typography.model_copy(deep=True),
    )
