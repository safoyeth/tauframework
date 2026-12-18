# -*- coding: utf-8 -*-
"""Слой 7 — TauInspector: единый фасад для validator, generator и xray."""

from __future__ import annotations

from tau.inspector.generator import TauComponentBlueprint, TauGenerator, TauSignalSpec
from tau.inspector.validator import TauValidator, ValidationIssue, contrast_ratio
from tau.inspector.xray import TauXRay


class TauInspector:
    """Слой 7 Tau: объединяет валидацию (validator), кодогенерацию (generator) и рентген (xray)."""

    validator = TauValidator
    generator = TauGenerator
    xray = TauXRay


__all__ = [
    "TauInspector",
    "TauValidator",
    "ValidationIssue",
    "contrast_ratio",
    "TauGenerator",
    "TauComponentBlueprint",
    "TauSignalSpec",
    "TauXRay",
]
