# -*- coding: utf-8 -*-
"""Виджеты Уровня 1 (Базовые атомы): TauBadge, TauChip, TauButton, TauIconButton, TauSwitch, TauSlider."""

from __future__ import annotations

from typing import Optional

from PyQt6.QtCore import QEasingCurve, QPropertyAnimation, QRectF, QSize, Qt, pyqtProperty, pyqtSignal
from PyQt6.QtGui import QColor, QMouseEvent, QPainter, QPen
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QSlider, QWidget

from tau.animator.animator import TauAnimationPreset, TauAnimator
from tau.compositor.sound_engine import TauCompositor
from tau.data_mediator.mediator import TauDataMediator
from tau.decorator.decorator import TauDecorator
from tau.decorator.theme_engine import TauThemeEngine
from tau.foundation.icons import TauIconEngine
from tau.orchestrator.orchestrator import TauOrchestrator


class TauBadge(QLabel):
    """Атом-индикатор (счётчик или точка) с поддержкой реактивной привязки к ``TauDataMediator``.

    Args:
        value: Начальное числовое или строковое значение бейджа.
        parent: Родительский виджет.
        variant: Семантический цвет (``accent``, ``error``, ``warning``, ``success``, ``info``).
        shape: Форма бейджа (``pill``, ``circle``, ``dot``).
        hide_zero: Скрывать ли бейдж автоматически при значении ``0`` или пустой строке.
    """

    def __init__(
        self,
        value: int | str = 0,
        parent: Optional[QWidget] = None,
        *,
        variant: str = "accent",
        shape: str = "pill",
        hide_zero: bool = True,
    ) -> None:
        super().__init__("", parent)
        self._hide_zero = hide_zero
        self._shape = shape
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        TauDecorator.decorate(self, component="TauBadge", variant=variant, shape=shape)
        self.set_value(value)

    def set_value(self, value: int | str) -> None:
        """Обновляет значение бейджа и управляет его видимостью."""
        if self._shape == "dot":
            self.setText("")
            is_zero = value in (0, "", None, False)
            self.setVisible(not (self._hide_zero and is_zero))
            return

        if isinstance(value, int):
            self.setText("99+" if value > 99 else str(value))
            self.setVisible(not (self._hide_zero and value <= 0))
        else:
            txt = str(value or "").strip()
            self.setText(txt)
            self.setVisible(not (self._hide_zero and not txt))

    def bind_to_mediator(self, mediator: TauDataMediator, badge_id: str) -> None:
        """Подписывает бейдж на автоматические обновления от ``TauDataMediator``.

        Args:
            mediator: Экземпляр медиатора данных.
            badge_id: Идентификатор правила ``TauBadgeBinding``.
        """
        def _on_badges(values: dict) -> None:
            if badge_id in values:
                self.set_value(values[badge_id])

        mediator.badges_updated.connect(_on_badges)
        if badge_id in mediator.badge_values:
            self.set_value(mediator.badge_values[badge_id])


class TauChip(TauOrchestrator, TauCompositor, QFrame):
    """Интерактивный чип (тег/пилюля) с опциональной иконкой, выбором и кнопкой удаления.

    Signals:
        clicked: Испускается при клике по чипу.
        toggled(bool): Испускается при переключении выбора (если ``selectable=True``).
        removed(str): Испускается при нажатии на кнопку удаления с текстом чипа.
    """

    clicked = pyqtSignal()
    toggled = pyqtSignal(bool)
    removed = pyqtSignal(str)

    def __init__(
        self,
        text: str,
        parent: Optional[QWidget] = None,
        *,
        icon_name: str = "",
        selectable: bool = False,
        removable: bool = False,
        sound_enabled: bool = True,
    ) -> None:
        super().__init__(parent)
        self._text = text
        self._selectable = selectable
        self._selected = False
        self._sound_enabled = sound_enabled
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        lay = QHBoxLayout(self)
        lay.setContentsMargins(8, 2, 8, 2)
        lay.setSpacing(6)

        self._icon_name = icon_name
        self._icon_lbl: Optional[QLabel] = None
        if icon_name:
            self._icon_lbl = QLabel(self)
            lay.addWidget(self._icon_lbl)

        self._text_lbl = QLabel(text, self)
        lay.addWidget(self._text_lbl)

        if removable:
            btn_rm = QPushButton("x", self)
            btn_rm.setFixedSize(18, 18)
            btn_rm.setStyleSheet("border: none; padding: 0; font-weight: 700; background: transparent;")
            btn_rm.clicked.connect(self._on_remove)
            lay.addWidget(btn_rm)

        TauThemeEngine.instance().theme_changed.connect(self._refresh_chip_icon)
        self._refresh_chip_icon()
        TauDecorator.decorate(self, component="TauChip")

    def _refresh_chip_icon(self, _theme=None) -> None:
        if self._icon_lbl is None or not self._icon_name:
            return
        c = TauThemeEngine.instance().current_theme.colors
        color = c.accent_text if self._selected else c.text
        self._icon_lbl.setPixmap(TauIconEngine.instance().icon(self._icon_name, color).pixmap(14, 14))

    def is_selected(self) -> bool:
        """Возвращает текущее состояние выбора чипа."""
        return self._selected

    def set_selected(self, selected: bool) -> None:
        """Устанавливает состояние выбора и обновляет визуальный стиль."""
        if self._selected == selected:
            return
        self._selected = bool(selected)
        self.setProperty("tauSelected", "true" if self._selected else "false")
        self._refresh_chip_icon()
        TauDecorator.decorate(self, component="TauChip")
        self.set_tau_state("selected", self._selected)
        self.toggled.emit(self._selected)

    def _on_remove(self) -> None:
        if self._sound_enabled:
            self.play_tau_sound("collapse")
        self.removed.emit(self._text)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if self._sound_enabled:
            self.play_tau_sound("click")
        self.clicked.emit()
        if self._selectable:
            self.set_selected(not self._selected)
        super().mousePressEvent(event)


class TauButton(TauOrchestrator, TauCompositor, QPushButton):
    """Базовая кнопка Tau с поддержкой вариантов, форм, размеров, иконок, режима ``icon_only`` и звука.

    Args:
        text: Текст кнопки.
        parent: Родительский виджет.
        icon_name: Имя иконки QtAwesome (например, ``fa5s.save``).
        variant: Вариант цвета (``default``, ``accent``, ``success``, ``warning``, ``error``, ``info``).
        shape: Форма (``rect``, ``pill``, ``square``, ``round``).
        size: Размер (``sm``, ``md``, ``lg``).
        sound: Имя пресета звука ``TauCompositor`` при клике (пустая строка — без звука).
    """

    def __init__(
        self,
        text: str = "",
        parent: Optional[QWidget] = None,
        *,
        icon_name: str = "",
        variant: str = "default",
        shape: str = "rect",
        size: str = "md",
        sound: str = "click",
    ) -> None:
        super().__init__(text, parent)
        self._full_text = text
        self._icon_name = icon_name
        self._variant = variant
        self._shape = shape
        self._size = size
        self._sound_event = sound
        self._icon_only = False

        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.animator = TauAnimator(self, TauAnimationPreset(name="button_fade", duration_ms=140))
        self.clicked.connect(self._on_clicked_sound)
        TauThemeEngine.instance().theme_changed.connect(self._refresh_icon)

        self._apply_decoration()
        self._refresh_icon()
        if self._shape == "round":
            h = TauThemeEngine.instance().current_theme.geometry.control_height_md
            self.setFixedSize(h, h)

    def _apply_decoration(self) -> None:
        TauDecorator.decorate(
            self,
            component="TauButton",
            variant=self._variant,
            shape=self._shape,
            size=self._size,
        )

    def _refresh_icon(self, _theme=None) -> None:
        if not self._icon_name:
            return
        t = TauThemeEngine.instance().current_theme
        c = t.colors
        icon_color = c.accent_text if self._variant in ("accent", "primary") else ("#FFFFFF" if self._variant in ("success", "warning", "error", "info") else c.text)
        self.setIcon(TauIconEngine.instance().icon(self._icon_name, icon_color))
        px = 14 if self._size == "sm" else (18 if self._size == "lg" else 16)
        self.setIconSize(QSize(px, px))

    def set_icon_only(self, icon_only: bool) -> None:
        """Переключает кнопку между обычным видом (иконка + текст) и компактным квадратом (только иконка)."""
        self._icon_only = bool(icon_only)
        self.set_tau_state("icon_only", self._icon_only)
        if self._icon_only:
            self.setToolTip(self._full_text)
            self.setText("")
            h = TauThemeEngine.instance().current_theme.geometry.control_height_md
            self.setFixedSize(h, h)
            self._shape = "square"
        else:
            self.setText(self._full_text)
            self.setMinimumSize(0, 0)
            self.setMaximumSize(16777215, 16777215)
            self._shape = "rect"
        self._apply_decoration()

    def _on_clicked_sound(self) -> None:
        if self._sound_event:
            self.play_tau_sound(self._sound_event)


class TauIconButton(TauButton):
    """Компактная кнопка-иконка (квадратная или круглая) с переключением иконки по состоянию ``active``."""

    def __init__(
        self,
        icon_name: str,
        parent: Optional[QWidget] = None,
        *,
        active_icon_name: str = "",
        tooltip: str = "",
        variant: str = "default",
        shape: str = "square",
        size_px: int = 36,
        sound: str = "click",
    ) -> None:
        self._base_icon_name = icon_name
        self._active_icon_name = active_icon_name or icon_name
        self._active = False
        super().__init__("", parent, icon_name=icon_name, variant=variant, shape=shape, sound=sound)
        self.setFixedSize(size_px, size_px)
        if tooltip:
            self.setToolTip(tooltip)

    def set_active(self, active: bool) -> None:
        """Переключает активное состояние и обновляет иконку."""
        self._active = bool(active)
        self._icon_name = self._active_icon_name if self._active else self._base_icon_name
        self.set_tau_state("active", self._active)
        self._refresh_icon()

    def is_active(self) -> bool:
        """Возвращает текущее активное состояние кнопки-иконки."""
        return self._active


class TauSwitch(TauOrchestrator, TauCompositor, QWidget):
    """Анимированный переключатель Tau (вкл/выкл) с плавным ходом бегунка на ``QPropertyAnimation``.

    Signals:
        toggled(bool): Испускается при изменении состояния переключателя.
    """

    toggled = pyqtSignal(bool)

    def __init__(self, parent: Optional[QWidget] = None, *, checked: bool = False, sound: str = "click") -> None:
        super().__init__(parent)
        self._checked = bool(checked)
        self._thumb_pos = 1.0 if self._checked else 0.0
        self._sound_event = sound
        self.setFixedSize(46, 26)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        self._anim = QPropertyAnimation(self, b"thumbPosition", self)
        self._anim.setDuration(170)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        TauThemeEngine.instance().theme_changed.connect(lambda _t: self.update())
        TauDecorator.decorate(self, component="TauSwitch")

    def _get_thumb_pos(self) -> float:
        return self._thumb_pos

    def _set_thumb_pos(self, val: float) -> None:
        self._thumb_pos = float(val)
        self.update()

    thumbPosition = pyqtProperty(float, fget=_get_thumb_pos, fset=_set_thumb_pos)

    def isChecked(self) -> bool:
        """Возвращает текущее состояние переключателя."""
        return self._checked

    def setChecked(self, checked: bool, animate: bool = True) -> None:
        """Программно устанавливает состояние переключателя."""
        target = bool(checked)
        if self._checked == target:
            return
        self._checked = target
        self.set_tau_state("checked", self._checked)
        end_val = 1.0 if self._checked else 0.0
        if animate:
            self._anim.stop()
            self._anim.setStartValue(self._thumb_pos)
            self._anim.setEndValue(end_val)
            self._anim.start()
        else:
            self._thumb_pos = end_val
            self.update()
        self.toggled.emit(self._checked)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if self._sound_event:
            self.play_tau_sound(self._sound_event)
        self.setChecked(not self._checked, animate=True)
        super().mousePressEvent(event)

    def paintEvent(self, event) -> None:
        t = TauThemeEngine.instance().current_theme
        c = t.colors
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        rect = QRectF(1, 1, self.width() - 2, self.height() - 2)
        radius = rect.height() / 2.0
        track_color = QColor(c.accent) if self._checked else QColor(c.border)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(track_color)
        p.drawRoundedRect(rect, radius, radius)

        margin = 3.0
        d = rect.height() - margin * 2.0
        x = rect.left() + margin + self._thumb_pos * (rect.width() - d - margin * 2.0)
        p.setBrush(QColor("#FFFFFF"))
        p.drawEllipse(QRectF(x, rect.top() + margin, d, d))
        p.end()


class TauSlider(QSlider):
    """Базовый кастомный слайдер Tau (будущий предок ``EggSlider``).

    Отрисовывает чистый трек, акцентную полосу прогресса и круглый бегунок по токенам активной темы.
    """

    def __init__(
        self,
        orientation: Qt.Orientation = Qt.Orientation.Horizontal,
        parent: Optional[QWidget] = None,
        *,
        minimum: int = 0,
        maximum: int = 100,
        value: int = 40,
    ) -> None:
        super().__init__(orientation, parent)
        self.setRange(minimum, maximum)
        self.setValue(value)
        self.setMinimumHeight(28)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        TauThemeEngine.instance().theme_changed.connect(lambda _t: self.update())
        TauDecorator.decorate(self, component="TauSlider")

    def paintEvent(self, event) -> None:
        if self.orientation() != Qt.Orientation.Horizontal:
            super().paintEvent(event)
            return
        t = TauThemeEngine.instance().current_theme
        c = t.colors
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        pad = 10
        track_h = 6
        cy = self.height() / 2.0
        track_w = max(1, self.width() - pad * 2)
        span = max(1, self.maximum() - self.minimum())
        ratio = (self.value() - self.minimum()) / span

        # Базовый трек
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(c.border))
        p.drawRoundedRect(QRectF(pad, cy - track_h / 2.0, track_w, track_h), 3, 3)

        # Заполненная часть
        fill_w = track_w * ratio
        p.setBrush(QColor(c.accent))
        p.drawRoundedRect(QRectF(pad, cy - track_h / 2.0, fill_w, track_h), 3, 3)

        # Бегунок
        thumb_r = 8.0
        tx = pad + fill_w
        p.setBrush(QColor("#FFFFFF"))
        p.setPen(QPen(QColor(c.accent), 2.0))
        p.drawEllipse(QRectF(tx - thumb_r, cy - thumb_r, thumb_r * 2, thumb_r * 2))
        p.end()
