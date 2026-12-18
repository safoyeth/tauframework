# -*- coding: utf-8 -*-
"""Tau Framework — 7-слойный модульный UI-фреймворк поверх PyQt6."""

from __future__ import annotations

__version__ = "0.1.0"

from tau.foundation.typography import TauFontRegistry, TauTypographyRole, TauTypographyScale
from tau.foundation.tokens import (
    TauColorTokens,
    TauGeometryTokens,
    TauDesignSystemSpec,
    TauThemeSpec,
    BUILTIN_DESIGN_SYSTEMS,
    create_default_theme,
)
from tau.foundation.icons import TauIconEngine
from tau.decorator.theme_engine import TauThemeEngine
from tau.decorator.decorator import TauDecorator
from tau.animator.animator import TauAnimator, TauAnimationPreset
from tau.compositor.sound_engine import TauSoundEngine, TauCompositor
from tau.orchestrator.orchestrator import TauOrchestrator
from tau.combinator.combinator import TauCombinator
from tau.data_mediator.mediator import TauDataMediator, TauBadgeBinding
from tau.inspector.inspector import TauInspector
from tau.widgets.foundation import TauSurface, TauLabel, TauDivider
from tau.widgets.atoms import TauBadge, TauChip, TauButton, TauIconButton, TauSwitch, TauSlider
from tau.widgets.combinators import TauButtonPanel
from tau.widgets.inputs import TauTextField, TauSearchField, TauPasswordField, TauSelectField
from tau.widgets.navigation import TauTabsWithBadges

__all__ = [
    "__version__",
    "TauFontRegistry",
    "TauTypographyRole",
    "TauTypographyScale",
    "TauColorTokens",
    "TauGeometryTokens",
    "TauDesignSystemSpec",
    "TauThemeSpec",
    "BUILTIN_DESIGN_SYSTEMS",
    "create_default_theme",
    "TauIconEngine",
    "TauThemeEngine",
    "TauDecorator",
    "TauAnimator",
    "TauAnimationPreset",
    "TauSoundEngine",
    "TauCompositor",
    "TauOrchestrator",
    "TauCombinator",
    "TauDataMediator",
    "TauBadgeBinding",
    "TauInspector",
    "TauSurface",
    "TauLabel",
    "TauDivider",
    "TauBadge",
    "TauChip",
    "TauButton",
    "TauIconButton",
    "TauSwitch",
    "TauSlider",
    "TauButtonPanel",
    "TauTextField",
    "TauSearchField",
    "TauPasswordField",
    "TauSelectField",
    "TauTabsWithBadges",
]
