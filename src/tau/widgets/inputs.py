# -*- coding: utf-8 -*-
"""Виджеты Уровня 2 (Составные поля ввода в стиле MUI): TauTextField, TauSearchField, TauPasswordField, TauSelectField."""

from __future__ import annotations

from typing import Iterable, Optional

from PyQt6.QtCore import QEvent, QObject, QSize, Qt, pyqtSignal
from PyQt6.QtWidgets import QComboBox, QFrame, QHBoxLayout, QLabel, QLineEdit, QToolButton, QVBoxLayout, QWidget

from tau.combinator.combinator import TauCombinator
from tau.decorator.decorator import TauDecorator
from tau.decorator.theme_engine import TauThemeEngine
from tau.foundation.icons import TauIconEngine
from tau.inspector.validator import TauValidator
from tau.widgets.foundation import TauLabel


class TauTextField(TauCombinator):
    """Составное поле ввода в стиле MUI TextField (``outlined``, ``filled``, ``standard``).

    Поддерживает заголовок поля (label), слоты иконок слева/справа (start/end adornments),
    строку подсказки или ошибки (helper/error text) и встроенную regex-валидацию через
    ``TauInspector.validator``.

    Signals:
        textChanged(str): Испускается при изменении текста.
        returnPressed(): Испускается при нажатии Enter.
        validationChanged(bool, str): Испускается при проверке валидности ``(is_valid, message)``.
    """

    textChanged = pyqtSignal(str)
    returnPressed = pyqtSignal()
    validationChanged = pyqtSignal(bool, str)

    def __init__(
        self,
        label: str = "",
        parent: Optional[QWidget] = None,
        *,
        placeholder: str = "",
        field_variant: str = "outlined",  # outlined | filled | standard
        start_icon: str = "",
        helper_text: str = "",
        clearable: bool = False,
    ) -> None:
        super().__init__(parent)
        self._field_variant = field_variant
        self._base_helper = helper_text
        self._start_icon_name = start_icon
        self._regex_pattern: Optional[str] = None
        self._regex_error_msg: str = "Неверный формат"
        self._state: str = "default"  # default | error | success

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(4)

        self._label_widget: Optional[TauLabel] = None
        if label:
            self._label_widget = TauLabel(label, self, role="caption", muted=True)
            root.addWidget(self._label_widget)

        self._box = QFrame(self)
        self._box.setProperty("tauComponent", "TauTextFieldBox")
        self._box.setProperty("tauFieldVariant", field_variant)
        self._box.setProperty("tauFocused", "false")
        self._box.setProperty("tauState", "default")
        box_lay = QHBoxLayout(self._box)
        box_lay.setContentsMargins(8, 4, 8, 4)
        box_lay.setSpacing(6)

        self._start_icon_lbl: Optional[QLabel] = None
        if start_icon:
            self._start_icon_lbl = QLabel(self._box)
            box_lay.addWidget(self._start_icon_lbl)

        self.input = QLineEdit(self._box)
        self.input.setProperty("tauInnerInput", "true")
        if placeholder:
            self.input.setPlaceholderText(placeholder)
        self.input.installEventFilter(self)
        self.input.textChanged.connect(self._on_text_changed)
        self.input.returnPressed.connect(self.returnPressed.emit)
        box_lay.addWidget(self.input, 1)

        self._end_slot_layout = QHBoxLayout()
        self._end_slot_layout.setContentsMargins(0, 0, 0, 0)
        self._end_slot_layout.setSpacing(4)
        box_lay.addLayout(self._end_slot_layout)

        self._clear_btn: Optional[QToolButton] = None
        if clearable:
            self._clear_btn = self.add_end_action("fa5s.times", "Очистить", self.clear)
            self._clear_btn.setVisible(False)

        root.addWidget(self._box)

        self._helper_lbl = TauLabel(helper_text, self, role="caption", muted=True)
        self._helper_lbl.setVisible(bool(helper_text))
        root.addWidget(self._helper_lbl)

        self.register_slot("input", self.input)
        self.register_slot("box", self._box)
        TauThemeEngine.instance().theme_changed.connect(self._refresh_icons)
        self._refresh_icons()
        TauDecorator.decorate(self, component="TauTextField")

    def add_end_action(self, icon_name: str, tooltip: str, callback) -> QToolButton:
        """Добавляет компактную кнопку-действие в правый слот поля ввода."""
        btn = QToolButton(self._box)
        btn.setAutoRaise(True)
        btn.setFixedSize(22, 22)
        btn.setIconSize(QSize(13, 13))
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.setToolTip(tooltip)
        btn.setProperty("tauEndIconName", icon_name)
        btn.clicked.connect(callback)
        self._end_slot_layout.addWidget(btn)
        self._refresh_icons()
        return btn

    def _refresh_icons(self, _theme=None) -> None:
        c = TauThemeEngine.instance().current_theme.colors
        if self._start_icon_lbl is not None and self._start_icon_name:
            self._start_icon_lbl.setPixmap(
                TauIconEngine.instance().icon(self._start_icon_name, c.text_muted).pixmap(14, 14)
            )
        for i in range(self._end_slot_layout.count()):
            item = self._end_slot_layout.itemAt(i)
            w = item.widget() if item else None
            if isinstance(w, QToolButton):
                ic_name = w.property("tauEndIconName")
                if ic_name:
                    w.setIcon(TauIconEngine.instance().icon(str(ic_name), c.text_muted))

    def text(self) -> str:
        """Возвращает текущий текст поля."""
        return self.input.text()

    def setText(self, text: str) -> None:
        """Устанавливает текст поля."""
        self.input.setText(text)

    def clear(self) -> None:
        """Очищает текст поля."""
        self.input.clear()

    def set_validator_regex(self, pattern: str, error_message: str = "Неверный формат") -> None:
        """Подключает автоматическую проверку текста по регулярному выражению через ``TauValidator``."""
        self._regex_pattern = pattern
        self._regex_error_msg = error_message
        self.validate()

    def validate(self) -> bool:
        """Выполняет валидацию и обновляет визуальное состояние поля (``default`` / ``error`` / ``success``)."""
        if not self._regex_pattern:
            return True
        val = self.text()
        if not val:
            self.set_state("default", self._base_helper)
            self.validationChanged.emit(True, "")
            return True
        err = TauValidator.validate_regex(val, self._regex_pattern, self._regex_error_msg)
        if err:
            self.set_state("error", err)
            self.validationChanged.emit(False, err)
            return False
        self.set_state("success", "Корректно")
        self.validationChanged.emit(True, "")
        return True

    def set_state(self, state: str, helper_message: Optional[str] = None) -> None:
        """Устанавливает состояние поля (``default``, ``error``, ``success``) и текст подсказки."""
        self._state = state
        self._box.setProperty("tauState", state)
        TauDecorator.decorate(self._box)
        if helper_message is not None:
            self._helper_lbl.setText(helper_message)
            self._helper_lbl.setVisible(bool(helper_message))
        self._helper_lbl.setProperty("tauHelperState", state)
        TauDecorator.decorate(self._helper_lbl)

    def _on_text_changed(self, value: str) -> None:
        if self._clear_btn is not None:
            self._clear_btn.setVisible(bool(value))
        if self._regex_pattern:
            self.validate()
        self.textChanged.emit(value)

    def eventFilter(self, obj: QObject, event: QEvent) -> bool:
        if obj is self.input:
            if event.type() == QEvent.Type.FocusIn:
                self._box.setProperty("tauFocused", "true")
                TauDecorator.decorate(self._box)
            elif event.type() == QEvent.Type.FocusOut:
                self._box.setProperty("tauFocused", "false")
                TauDecorator.decorate(self._box)
        return super().eventFilter(obj, event)


class TauSearchField(TauTextField):
    """Поле поиска в стиле MUI Search Input с иконкой лупы и кнопкой очистки.

    Signals:
        searchSubmitted(str): Испускается при нажатии Enter с текущим поисковым запросом.
    """

    searchSubmitted = pyqtSignal(str)

    def __init__(
        self,
        label: str = "Поиск",
        parent: Optional[QWidget] = None,
        *,
        placeholder: str = "Введите запрос...",
        field_variant: str = "outlined",
    ) -> None:
        super().__init__(
            label=label,
            parent=parent,
            placeholder=placeholder,
            field_variant=field_variant,
            start_icon="fa5s.search",
            clearable=True,
        )
        self.returnPressed.connect(lambda: self.searchSubmitted.emit(self.text()))
        TauDecorator.decorate(self, component="TauSearchField")


class TauPasswordField(TauTextField):
    """Поле ввода пароля с переключателем видимости символов."""

    def __init__(
        self,
        label: str = "Пароль",
        parent: Optional[QWidget] = None,
        *,
        placeholder: str = "Введите пароль...",
        field_variant: str = "outlined",
    ) -> None:
        super().__init__(
            label=label,
            parent=parent,
            placeholder=placeholder,
            field_variant=field_variant,
            start_icon="fa5s.lock",
        )
        self._revealed = False
        self.input.setEchoMode(QLineEdit.EchoMode.Password)
        self._eye_btn = self.add_end_action("fa5s.eye", "Показать / скрыть пароль", self.toggle_visibility)
        TauDecorator.decorate(self, component="TauPasswordField")

    def toggle_visibility(self) -> None:
        """Переключает отображение символов пароля."""
        self._revealed = not self._revealed
        self.input.setEchoMode(QLineEdit.EchoMode.Normal if self._revealed else QLineEdit.EchoMode.Password)
        self._eye_btn.setProperty("tauEndIconName", "fa5s.eye-slash" if self._revealed else "fa5s.eye")
        self._refresh_icons()


class TauSelectField(TauCombinator):
    """Выпадающий список в стиле MUI SelectField с заголовком и строкой подсказки.

    Signals:
        currentTextChanged(str): Испускается при выборе элемента.
    """

    currentTextChanged = pyqtSignal(str)

    def __init__(
        self,
        label: str = "",
        items: Optional[Iterable[str]] = None,
        parent: Optional[QWidget] = None,
        *,
        helper_text: str = "",
    ) -> None:
        super().__init__(parent)
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(4)

        if label:
            root.addWidget(TauLabel(label, self, role="caption", muted=True))

        self.combo = QComboBox(self)
        if items:
            self.combo.addItems(list(items))
        self.combo.currentTextChanged.connect(self.currentTextChanged.emit)
        root.addWidget(self.combo)

        if helper_text:
            root.addWidget(TauLabel(helper_text, self, role="caption", muted=True))

        self.register_slot("combo", self.combo)
        TauDecorator.decorate(self, component="TauSelectField")

    def currentText(self) -> str:
        """Возвращает текст выбранного пункта."""
        return self.combo.currentText()
