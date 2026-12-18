# -*- coding: utf-8 -*-
"""Слой 2 — TauAnimator: декларативные пресеты анимаций и подключаемые эффекты."""

from __future__ import annotations

from typing import Optional
from pydantic import BaseModel, Field
from PyQt6.QtCore import QEasingCurve, QEvent, QObject, QPropertyAnimation
from PyQt6.QtWidgets import QGraphicsOpacityEffect, QWidget


class TauAnimationPreset(BaseModel):
    """Декларативный конфиг анимации (хранится в JSON/YAML, масштабируется через intensity)."""

    name: str = "fade_in"
    duration_ms: int = Field(default=180, ge=0, le=5000)
    easing: str = "OutCubic"
    intensity: float = Field(default=1.0, ge=0.0, le=2.0)

    def to_qt_easing(self) -> QEasingCurve.Type:
        return getattr(QEasingCurve.Type, self.easing, QEasingCurve.Type.OutCubic)


class TauAnimator(QObject):
    """Подключаемый контроллер анимаций (composition через eventFilter, без наследования QWidget)."""

    def __init__(self, target: QWidget, preset: Optional[TauAnimationPreset] = None) -> None:
        super().__init__(target)
        self.target = target
        self.preset = preset or TauAnimationPreset()
        self._active_anim: Optional[QPropertyAnimation] = None
        target.installEventFilter(self)

    def play_fade_in(self) -> None:
        if self.preset.duration_ms <= 0 or self.preset.intensity <= 0:
            return
        eff = QGraphicsOpacityEffect(self.target)
        self.target.setGraphicsEffect(eff)
        anim = QPropertyAnimation(eff, b"opacity", self)
        anim.setDuration(max(20, int(self.preset.duration_ms / max(0.25, self.preset.intensity))))
        anim.setStartValue(0.0)
        anim.setEndValue(1.0)
        anim.setEasingCurve(self.preset.to_qt_easing())
        anim.finished.connect(lambda: self.target.setGraphicsEffect(None))
        self._active_anim = anim
        anim.start()

    def eventFilter(self, obj: QObject, event: QEvent) -> bool:
        return super().eventFilter(obj, event)
