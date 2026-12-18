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
    guideline_url: str = ""
    recommended_fonts: list[str] = Field(default_factory=list)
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
        description="Выраженные скругления, tonal elevation, кнопки-капсулы, ripple-физика и floating labels.",
        guideline_url="https://m3.material.io/",
        recommended_fonts=["Roboto", "Inter", "Noto Sans"],
        geometry=TauGeometryTokens(radius_xs=6, radius_sm=10, radius_md=16, radius_lg=24, control_height_md=40),
        uses_ripple=True,
        default_animation_ms=200,
        default_easing="OutCubic",
    ),
    "glass": TauDesignSystemSpec(
        id="glass",
        name="Glass (Translucent)",
        description="Полупрозрачные стеклянные поверхности, тонкие световые рамки и глубокий фон.",
        guideline_url="https://developer.apple.com/design/human-interface-guidelines/materials",
        recommended_fonts=["Inter", "Cantarell", "DejaVu Sans"],
        geometry=TauGeometryTokens(radius_xs=8, radius_sm=12, radius_md=18, radius_lg=24, control_height_md=38),
        uses_translucent_surface=True,
        surface_opacity=0.82,
        default_animation_ms=240,
        default_easing="OutQuart",
    ),
    "fluent2": TauDesignSystemSpec(
        id="fluent2",
        name="Fluent 2 (Windows 11)",
        description="Чёткая геометрия, reveal-рамки при наведении, нижний акцентный контур полей ввода.",
        guideline_url="https://fluent2.microsoft.design/",
        recommended_fonts=["Segoe UI", "Inter", "Ubuntu"],
        geometry=TauGeometryTokens(radius_xs=3, radius_sm=4, radius_md=8, radius_lg=12, control_height_md=34),
        uses_reveal_border=True,
        default_animation_ms=160,
        default_easing="OutCubic",
    ),
    "cupertino": TauDesignSystemSpec(
        id="cupertino",
        name="Cupertino (macOS HIG)",
        description="Компактные пропорции, пружинные переходы, мягкие серые поверхности и системный синий.",
        guideline_url="https://developer.apple.com/design/human-interface-guidelines/",
        recommended_fonts=["SF Pro Text", "Inter", "Cantarell"],
        geometry=TauGeometryTokens(radius_xs=5, radius_sm=7, radius_md=11, radius_lg=16, control_height_md=32),
        default_animation_ms=220,
        default_easing="OutBack",
    ),
    "enterprise": TauDesignSystemSpec(
        id="enterprise",
        name="Enterprise Compact",
        description="Плотная сетка для таблиц, форм и аналитики; минимальные радиусы и мгновенный отклик.",
        guideline_url="https://jetbrains.github.io/ui/",
        recommended_fonts=["Inter", "JetBrains Mono", "DejaVu Sans"],
        geometry=TauGeometryTokens(radius_xs=2, radius_sm=3, radius_md=4, radius_lg=6, control_height_sm=24, control_height_md=28, control_height_lg=34),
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
    """Создаёт базовую тему строго по гайдлайну выбранной дизайн-системы.

    Каждая дизайн-система имеет собственные фирменные акценты, поверхности и геометрию,
    чтобы визуально чётко отличаться от остальных.

    Args:
        design_system: Идентификатор дизайн-системы (``material3``, ``glass``, ``fluent2``, ``cupertino``, ``enterprise``).
        mode: Режим палитры (``light`` или ``dark``).

    Returns:
        Полностью сконфигурированный экземпляр ``TauThemeSpec``.
    """
    ds = BUILTIN_DESIGN_SYSTEMS.get(design_system, BUILTIN_DESIGN_SYSTEMS["material3"])
    colors = _DARK_COLORS.model_copy(deep=True) if mode == "dark" else _LIGHT_COLORS.model_copy(deep=True)

    if ds.id == "material3":
        if mode == "light":
            colors.bg = "#FEF7FF"
            colors.surface = "#F7F2FA"
            colors.surface_elevated = "#ECE6F0"
            colors.surface_hover = "#E3DAE9"
            colors.border = "#CAC4D0"
            colors.accent = "#6750A4"
            colors.accent_hover = "#523B8E"
            colors.accent_text = "#FFFFFF"
        else:
            colors.bg = "#141218"
            colors.surface = "#1D1B20"
            colors.surface_elevated = "#2B2930"
            colors.surface_hover = "#36343B"
            colors.border = "#49454F"
            colors.accent = "#D0BCFF"
            colors.accent_hover = "#B69DF8"
            colors.accent_text = "#381E72"
    elif ds.id == "glass":
        if mode == "dark":
            colors.bg = "#0A1022"
            colors.surface = "rgba(30, 44, 74, 0.72)"
            colors.surface_elevated = "rgba(44, 66, 108, 0.80)"
            colors.surface_hover = "rgba(62, 92, 146, 0.86)"
            colors.border = "rgba(180, 215, 255, 0.24)"
            colors.accent = "#38BDF8"
            colors.accent_hover = "#0EA5E9"
            colors.accent_text = "#082F49"
        else:
            colors.bg = "#DCE8FA"
            colors.surface = "rgba(255, 255, 255, 0.72)"
            colors.surface_elevated = "rgba(255, 255, 255, 0.88)"
            colors.surface_hover = "rgba(240, 247, 255, 0.94)"
            colors.border = "rgba(30, 64, 175, 0.18)"
            colors.accent = "#0284C7"
            colors.accent_hover = "#0369A1"
            colors.accent_text = "#FFFFFF"
    elif ds.id == "fluent2":
        if mode == "light":
            colors.bg = "#F3F3F3"
            colors.surface = "#FFFFFF"
            colors.surface_elevated = "#F9F9F9"
            colors.surface_hover = "#EDEDED"
            colors.border = "#D1D1D1"
            colors.accent = "#0067C0"
            colors.accent_hover = "#005A9E"
            colors.accent_text = "#FFFFFF"
        else:
            colors.bg = "#202020"
            colors.surface = "#2B2B2B"
            colors.surface_elevated = "#323232"
            colors.surface_hover = "#3D3D3D"
            colors.border = "#454545"
            colors.accent = "#4CC2FF"
            colors.accent_hover = "#33B4F5"
            colors.accent_text = "#001F33"
    elif ds.id == "cupertino":
        if mode == "light":
            colors.bg = "#F2F2F7"
            colors.surface = "#FFFFFF"
            colors.surface_elevated = "#E5E5EA"
            colors.surface_hover = "#DCDCE2"
            colors.border = "#C7C7CC"
            colors.accent = "#007AFF"
            colors.accent_hover = "#0062CC"
            colors.accent_text = "#FFFFFF"
        else:
            colors.bg = "#1C1C1E"
            colors.surface = "#2C2C2E"
            colors.surface_elevated = "#3A3A3C"
            colors.surface_hover = "#48484A"
            colors.border = "#48484A"
            colors.accent = "#0A84FF"
            colors.accent_hover = "#409CFF"
            colors.accent_text = "#FFFFFF"
    elif ds.id == "enterprise":
        if mode == "light":
            colors.bg = "#EBECEF"
            colors.surface = "#FFFFFF"
            colors.surface_elevated = "#F5F6F8"
            colors.surface_hover = "#E4E7EE"
            colors.border = "#C9CDD6"
            colors.accent = "#3574F0"
            colors.accent_hover = "#295FD1"
            colors.accent_text = "#FFFFFF"
        else:
            colors.bg = "#1E1F22"
            colors.surface = "#2B2D30"
            colors.surface_elevated = "#313338"
            colors.surface_hover = "#393B40"
            colors.border = "#43454A"
            colors.accent = "#3574F0"
            colors.accent_hover = "#4A84F5"
            colors.accent_text = "#FFFFFF"

    typo = ds.typography.model_copy(deep=True)
    if ds.recommended_fonts:
        typo.font_family = ds.recommended_fonts[0]
        typo.fallback_families = ds.recommended_fonts[1:] + ["Ubuntu", "Noto Sans", "DejaVu Sans", "Sans Serif"]

    return TauThemeSpec(
        id=f"{ds.id}-{mode}",
        name=f"{ds.name} ({'Тёмная' if mode == 'dark' else 'Светлая'})",
        design_system=ds.id,
        mode=mode,
        colors=colors,
        geometry=ds.geometry.model_copy(deep=True),
        typography=typo,
    )
