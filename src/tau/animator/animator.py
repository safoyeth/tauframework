# -*- coding: utf-8 -*-
"""Слой 2 — TauAnimator: событийные анимации (hover, click, show) и декларативные пресеты."""

from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field
from PyQt6.QtCore import QEasingCurve, QEvent, QObject, QPoint, QPropertyAnimation
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import QGraphicsDropShadowEffect, QGraphicsOpacityEffect, QWidget


class TauAnimationPreset(BaseModel):
    """Декларативный конфиг одного эффекта анимации (хранится в JSON/YAML).

    Attributes:
        name: Имя эффекта (``none``, ``fade``, ``pulse``, ``glow``, ``shake``, ``lift``).
        duration_ms: Базовая длительность в миллисекундах.
        easing: Имя кривой ``QEasingCurve.Type`` (например, ``OutCubic``, ``OutBack``).
        intensity: Множитель интенсивности эффекта (``0.0`` .. ``2.0``).
    """

    name: str = "fade"
    duration_ms: int = Field(default=180, ge=0, le=5000)
    easing: str = "OutCubic"
    intensity: float = Field(default=1.0, ge=0.0, le=2.0)

    def to_qt_easing(self) -> QEasingCurve.Type:
        """Преобразует строковое имя кривой в ``QEasingCurve.Type``."""
        return getattr(QEasingCurve.Type, self.easing, QEasingCurve.Type.OutCubic)


class TauAnimator(QObject):
    """Подключаемый контроллер анимаций с раздельными пресетами на ``hover``, ``click`` и ``show``.

    Работает через ``installEventFilter`` (композиция), не конфликтует с наследованием Qt.

    Args:
        target: Целевой виджет Qt.
        preset: Базовый пресет (обратная совместимость — используется как ``click_preset``).
        hover_preset: Пресет при наведении мыши (``Enter`` / ``Leave``).
        click_preset: Пресет при нажатии мышью.
        show_preset: Пресет при появлении виджета (``Show``).
    """

    def __init__(
        self,
        target: QWidget,
        preset: Optional[TauAnimationPreset] = None,
        *,
        hover_preset: Optional[TauAnimationPreset] = None,
        click_preset: Optional[TauAnimationPreset] = None,
        show_preset: Optional[TauAnimationPreset] = None,
    ) -> None:
        super().__init__(target)
        self.target = target
        self.preset = preset or TauAnimationPreset(name="fade", duration_ms=180)
        self.hover_preset = hover_preset or TauAnimationPreset(name="none", duration_ms=160)
        self.click_preset = click_preset or self.preset
        self.show_preset = show_preset or TauAnimationPreset(name="none", duration_ms=220)
        self._active_anim: Optional[QPropertyAnimation] = None
        target.installEventFilter(self)

    def _effective_duration(self, p: TauAnimationPreset) -> int:
        if p.duration_ms <= 0 or p.intensity <= 0:
            return 0
        return max(20, int(p.duration_ms / max(0.25, p.intensity)))

    def play_preset(self, preset: TauAnimationPreset) -> None:
        """Запускает указанный пресет анимации на целевом виджете."""
        name = (preset.name or "none").lower()
        dur = self._effective_duration(preset)
        if name == "none" or dur <= 0:
            return
        if name in ("fade", "fade_in"):
            self.play_fade_in(preset)
        elif name == "pulse":
            self.play_opacity_pulse(preset)
        elif name == "glow":
            self.play_glow(preset)
        elif name == "shake":
            self.play_shake(preset)
        elif name == "lift":
            self.play_lift(preset)

    def play_fade_in(self, preset: Optional[TauAnimationPreset] = None) -> None:
        """Плавное появление (opacity 0.0 -> 1.0)."""
        p = preset or self.preset
        dur = self._effective_duration(p)
        if dur <= 0:
            return
        eff = QGraphicsOpacityEffect(self.target)
        self.target.setGraphicsEffect(eff)
        anim = QPropertyAnimation(eff, b"opacity", self)
        anim.setDuration(dur)
        anim.setStartValue(0.0)
        anim.setEndValue(1.0)
        anim.setEasingCurve(p.to_qt_easing())
        anim.finished.connect(lambda: self.target.setGraphicsEffect(None))
        self._active_anim = anim
        anim.start()

    def play_opacity_pulse(self, preset: Optional[TauAnimationPreset] = None) -> None:
        """Короткий импульс прозрачности (1.0 -> 0.55 -> 1.0)."""
        p = preset or self.click_preset
        dur = self._effective_duration(p)
        if dur <= 0:
            return
        eff = QGraphicsOpacityEffect(self.target)
        self.target.setGraphicsEffect(eff)
        anim = QPropertyAnimation(eff, b"opacity", self)
        anim.setDuration(dur)
        anim.setKeyValueAt(0.0, 1.0)
        anim.setKeyValueAt(0.45, max(0.35, 1.0 - 0.35 * p.intensity))
        anim.setKeyValueAt(1.0, 1.0)
        anim.setEasingCurve(p.to_qt_easing())
        anim.finished.connect(lambda: self.target.setGraphicsEffect(None))
        self._active_anim = anim
        anim.start()

    def play_glow(self, preset: Optional[TauAnimationPreset] = None, active: bool = True) -> None:
        """Свечение вокруг виджета (``QGraphicsDropShadowEffect``)."""
        p = preset or self.hover_preset
        if not active:
            self.target.setGraphicsEffect(None)
            return
        dur = self._effective_duration(p)
        eff = QGraphicsDropShadowEffect(self.target)
        eff.setOffset(0, 0)
        eff.setColor(QColor(59, 130, 246, 170))
        eff.setBlurRadius(0.0)
        self.target.setGraphicsEffect(eff)
        anim = QPropertyAnimation(eff, b"blurRadius", self)
        anim.setDuration(max(40, dur))
        anim.setStartValue(0.0)
        anim.setEndValue(min(32.0, 18.0 * p.intensity))
        anim.setEasingCurve(p.to_qt_easing())
        self._active_anim = anim
        anim.start()

    def play_shake(self, preset: Optional[TauAnimationPreset] = None) -> None:
        """Горизонтальное встряхивание (удобно для ошибок и клик-отклика)."""
        p = preset or self.click_preset
        dur = self._effective_duration(p)
        if dur <= 0:
            return
        origin = self.target.pos()
        dx = max(2, int(6 * p.intensity))
        anim = QPropertyAnimation(self.target, b"pos", self)
        anim.setDuration(dur)
        anim.setKeyValueAt(0.0, origin)
        anim.setKeyValueAt(0.25, QPoint(origin.x() - dx, origin.y()))
        anim.setKeyValueAt(0.50, QPoint(origin.x() + dx, origin.y()))
        anim.setKeyValueAt(0.75, QPoint(origin.x() - dx // 2, origin.y()))
        anim.setKeyValueAt(1.0, origin)
        anim.setEasingCurve(p.to_qt_easing())
        self._active_anim = anim
        anim.start()

    def play_lift(self, preset: Optional[TauAnimationPreset] = None) -> None:
        """Мягкая тень с подъёмом при наведении (elevation lift)."""
        p = preset or self.hover_preset
        eff = QGraphicsDropShadowEffect(self.target)
        eff.setOffset(0, max(2, int(4 * p.intensity)))
        eff.setColor(QColor(0, 0, 0, 90))
        eff.setBlurRadius(min(28.0, 14.0 * p.intensity))
        self.target.setGraphicsEffect(eff)

    def eventFilter(self, obj: QObject, event: QEvent) -> bool:
        if obj is self.target:
            et = event.type()
            if et == QEvent.Type.Enter and self.hover_preset.name != "none":
                self.play_preset(self.hover_preset)
            elif et == QEvent.Type.Leave and self.hover_preset.name in ("glow", "lift"):
                self.target.setGraphicsEffect(None)
            elif et == QEvent.Type.MouseButtonPress and self.click_preset.name != "none":
                self.play_preset(self.click_preset)
            elif et == QEvent.Type.Show and self.show_preset.name != "none":
                self.play_preset(self.show_preset)
        return super().eventFilter(obj, event)
