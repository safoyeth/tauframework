# -*- coding: utf-8 -*-
"""TauWorkbench — метафреймворк-конструктор виджетов Tau: полный контроль Qt (градиенты, QSS-состояния, анимации по триггерам, нативные сигналы/слоты и библиотека)."""

from __future__ import annotations

from pathlib import Path
from typing import List, Optional

from PyQt6.QtCore import QMetaMethod, QSize, Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPlainTextEdit,
    QPushButton,
    QScrollArea,
    QSlider,
    QSpinBox,
    QSplitter,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from tau.animator.animator import TauAnimationPreset, TauAnimator
from tau.compositor.sound_engine import TauSoundEngine
from tau.decorator.decorator import TauDecorator
from tau.decorator.theme_engine import TauThemeEngine
from tau.inspector.generator import (
    TauComponentBlueprint,
    TauGenerator,
    TauGradientSpec,
    TauSignalSpec,
    TauSlotSpec,
    TauStateQssSpec,
    TauWiringRule,
    compile_blueprint_qss,
)
from tau.studio.icon_picker import TauIconPickerDialog, resolve_tau_icon
from tau.widgets.atoms import TauButton
from tau.widgets.foundation import TauLabel, TauSurface


BASE_QT_WIDGETS = [
    ("QPushButton", "Кнопка (QPushButton)"),
    ("QLineEdit", "Поле ввода (QLineEdit)"),
    ("QLabel", "Текст / Лейбл (QLabel)"),
    ("QSlider", "Слайдер (QSlider)"),
    ("QCheckBox", "Флажок (QCheckBox)"),
    ("QFrame", "Контейнер (QFrame)"),
]


def introspect_qt_signals(widget: QWidget) -> List[str]:
    """Извлекает список нативных Qt-сигналов виджета через ``QMetaObject``."""
    mo = widget.metaObject()
    sigs: List[str] = []
    for i in range(mo.methodCount()):
        m = mo.method(i)
        if m.methodType() == QMetaMethod.MethodType.Signal:
            sig = bytes(m.methodSignature()).decode("utf-8", errors="ignore")
            if sig and not sig.startswith(("destroyed", "objectNameChanged")):
                sigs.append(sig)
    return sorted(set(sigs))


class TauWorkbench(QWidget):
    """Метафреймворк-станок конструирования виджетов Tau по всем 7 слоям.

    Signals:
        component_saved(str, str): Испускается при сохранении компонента ``(class_name, py_path)``.
    """

    component_saved = pyqtSignal(str, str)

    def __init__(self, library_dir: Optional[Path | str] = None, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.library_dir = Path(library_dir) if library_dir else (Path(__file__).resolve().parents[1] / "widgets" / "library")
        self.library_dir.mkdir(parents=True, exist_ok=True)
        self._stage_widget: Optional[QWidget] = None
        self._stage_animator: Optional[TauAnimator] = None
        self._updating_ui = False
        self._state_qss_cache = TauStateQssSpec()

        root = QHBoxLayout(self)
        root.setContentsMargins(10, 10, 10, 10)
        root.setSpacing(10)

        splitter = QSplitter(Qt.Orientation.Horizontal, self)
        splitter.addWidget(self._build_left_palette())
        splitter.addWidget(self._build_center_stage())
        splitter.addWidget(self._build_right_layers())
        splitter.setSizes([230, 500, 480])
        root.addWidget(splitter)

        self.refresh_library()
        # Стартовый пресет — круглая кнопка с градиентом, hover glow, click pulse и звуком
        self.load_blueprint(
            TauComponentBlueprint(
                class_name="TauRoundButton",
                base_qt_class="QPushButton",
                text="",
                icon_name="fa5s.plus",
                active_icon_name="fa5s.check",
                icon_only=True,
                default_variant="accent",
                default_shape="round",
                width_px=52,
                height_px=52,
                border_radius=26,
                gradient=TauGradientSpec(kind="linear", color_start="#3B82F6", color_end="#8B5CF6", angle_deg=135),
                state_qss=TauStateQssSpec(
                    hover="border: 2px solid #FFFFFF;",
                    pressed="background-color: #1D4ED8;",
                ),
                hover_effect="glow",
                click_effect="pulse",
                click_sound="click",
                checkable=True,
            )
        )

    # --- Левая панель: Базовые Qt-виджеты + Моя библиотека Tau ---
    def _build_left_palette(self) -> QWidget:
        panel = TauSurface(self, elevation="elevated")
        lay = QVBoxLayout(panel)
        lay.setContentsMargins(10, 10, 10, 10)
        lay.setSpacing(8)

        lay.addWidget(TauLabel("1. Базовый Qt-виджет", panel, role="subtitle"))
        self.base_list = QListWidget(panel)
        for cls_name, title in BASE_QT_WIDGETS:
            item = QListWidgetItem(title)
            item.setData(Qt.ItemDataRole.UserRole, cls_name)
            self.base_list.addItem(item)
        self.base_list.itemClicked.connect(self._on_pick_base_widget)
        self.base_list.setMaximumHeight(190)
        lay.addWidget(self.base_list)

        lay.addWidget(TauLabel("2. Моя библиотека Tau", panel, role="subtitle"))
        self.lib_list = QListWidget(panel)
        self.lib_list.itemClicked.connect(self._on_pick_library_item)
        lay.addWidget(self.lib_list, 1)

        btn_refresh = TauButton("Обновить библиотеку", panel, icon_name="fa5s.sync", size="sm")
        btn_refresh.clicked.connect(self.refresh_library)
        lay.addWidget(btn_refresh)
        return panel

    # --- Центр: Имя, Живая сцена, Генерируемый код и Лог ---
    def _build_center_stage(self) -> QWidget:
        col = QWidget(self)
        lay = QVBoxLayout(col)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(10)

        top_bar = TauSurface(col, elevation="elevated")
        tl = QHBoxLayout(top_bar)
        tl.setContentsMargins(12, 8, 12, 8)
        tl.addWidget(TauLabel("Имя класса:", top_bar, role="body2", muted=True))
        self.class_name_edit = QLineEdit("TauRoundButton", top_bar)
        self.class_name_edit.textChanged.connect(self._rebuild_stage_and_code)
        self.btn_save_comp = TauButton("Сохранить в библиотеку", top_bar, icon_name="fa5s.save", variant="accent", size="sm")
        self.btn_save_comp.clicked.connect(self.save_current_component)
        tl.addWidget(self.class_name_edit, 1)
        tl.addWidget(self.btn_save_comp)
        lay.addWidget(top_bar)

        stage_card = TauSurface(col)
        sl = QVBoxLayout(stage_card)
        sl.setContentsMargins(16, 16, 16, 16)
        sl.addWidget(TauLabel("Живая сцена (Live Stage) — наводите мышь и кликайте для проверки всех слоёв", stage_card, role="caption", muted=True))
        self.stage_container = QWidget(stage_card)
        self.stage_layout = QVBoxLayout(self.stage_container)
        self.stage_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.stage_container.setMinimumHeight(210)
        sl.addWidget(self.stage_container, 1)
        lay.addWidget(stage_card, 2)

        bottom_tabs = QTabWidget(col)
        self.code_preview = QPlainTextEdit(bottom_tabs)
        self.code_preview.setReadOnly(True)
        self.qss_preview = QPlainTextEdit(bottom_tabs)
        self.qss_preview.setReadOnly(True)
        self.stage_log = QPlainTextEdit(bottom_tabs)
        self.stage_log.setReadOnly(True)
        bottom_tabs.addTab(self.code_preview, "Python-код")
        bottom_tabs.addTab(self.qss_preview, "Скомпилированный QSS")
        bottom_tabs.addTab(self.stage_log, "Лог событий")
        lay.addWidget(bottom_tabs, 2)
        return col

    # --- Правая панель: Полный контроль всех слоёв Tau ---
    def _build_right_layers(self) -> QWidget:
        tabs = QTabWidget(self)

        # === Слой 1: Decorator, Градиенты и QSS по состояниям ===
        sc1 = QScrollArea()
        sc1.setWidgetResizable(True)
        p_dec = QWidget()
        fl1 = QFormLayout(p_dec)
        fl1.setContentsMargins(12, 12, 12, 12)

        self.base_cls_combo = QComboBox(p_dec)
        for cls_name, _ in BASE_QT_WIDGETS:
            self.base_cls_combo.addItem(cls_name)
        self.text_edit = QLineEdit("", p_dec)

        # Выбор иконки через визуальный пикер
        icon_row = QHBoxLayout()
        self.icon_edit = QLineEdit("", p_dec)
        btn_pick_icon = TauButton("...", p_dec, size="sm")
        btn_pick_icon.setFixedWidth(36)
        btn_pick_icon.clicked.connect(lambda: self._open_icon_picker(self.icon_edit))
        icon_row.addWidget(self.icon_edit, 1)
        icon_row.addWidget(btn_pick_icon)

        self.icon_size_spin = QSpinBox(p_dec); self.icon_size_spin.setRange(10, 64); self.icon_size_spin.setValue(18)
        self.chk_icon_only = QCheckBox("Только иконка (скрыть текст)", p_dec)
        self.variant_combo = QComboBox(p_dec); self.variant_combo.addItems(["default", "accent", "success", "warning", "error", "info"])
        self.shape_combo = QComboBox(p_dec); self.shape_combo.addItems(["rect", "pill", "square", "round"])
        self.w_spin = QSpinBox(p_dec); self.w_spin.setRange(0, 600); self.w_spin.setSpecialValueText("Авто")
        self.h_spin = QSpinBox(p_dec); self.h_spin.setRange(0, 400); self.h_spin.setSpecialValueText("Авто")
        self.rad_spin = QSpinBox(p_dec); self.rad_spin.setRange(-1, 200); self.rad_spin.setSpecialValueText("Из темы")

        # Градиенты
        self.grad_kind_combo = QComboBox(p_dec); self.grad_kind_combo.addItems(["none", "linear", "radial"])
        self.grad_c1_edit = QLineEdit("#3B82F6", p_dec)
        self.grad_c2_edit = QLineEdit("#8B5CF6", p_dec)
        self.grad_angle_spin = QSpinBox(p_dec); self.grad_angle_spin.setRange(0, 360); self.grad_angle_spin.setValue(135)

        # Базовые цвета
        self.bg_edit = QLineEdit("", p_dec); self.bg_edit.setPlaceholderText("#HEX (если без градиента)")
        self.fg_edit = QLineEdit("", p_dec); self.fg_edit.setPlaceholderText("#HEX")
        self.border_edit = QLineEdit("", p_dec); self.border_edit.setPlaceholderText("#HEX")

        # QSS по псевдосостояниям Qt (:normal / :hover / :pressed / :checked / :disabled / :focus)
        self.qss_state_combo = QComboBox(p_dec)
        self.qss_state_combo.addItems(["normal", "hover", "pressed", "checked", "disabled", "focus"])
        self.qss_state_combo.currentTextChanged.connect(self._on_qss_state_switched)
        self.qss_state_edit = QPlainTextEdit(p_dec)
        self.qss_state_edit.setMaximumHeight(85)
        self.qss_state_edit.setPlaceholderText("CSS/QSS свойства для выбранного состояния, напр.: border: 2px solid #FFF;")
        self.qss_state_edit.textChanged.connect(self._on_qss_state_text_changed)

        fl1.addRow("Базовый Qt:", self.base_cls_combo)
        fl1.addRow("Текст / Placeholder:", self.text_edit)
        fl1.addRow("Иконка:", icon_row)
        fl1.addRow("Размер иконки (px):", self.icon_size_spin)
        fl1.addRow("", self.chk_icon_only)
        fl1.addRow("Вариант темы:", self.variant_combo)
        fl1.addRow("Форма (shape):", self.shape_combo)
        fl1.addRow("Ширина (px):", self.w_spin)
        fl1.addRow("Высота (px):", self.h_spin)
        fl1.addRow("Радиус (px):", self.rad_spin)
        fl1.addRow("Градиент:", self.grad_kind_combo)
        fl1.addRow("Градиент цвет 1:", self.grad_c1_edit)
        fl1.addRow("Градиент цвет 2:", self.grad_c2_edit)
        fl1.addRow("Угол градиента:", self.grad_angle_spin)
        fl1.addRow("Фон (#HEX):", self.bg_edit)
        fl1.addRow("Цвет текста (#HEX):", self.fg_edit)
        fl1.addRow("Рамка (#HEX):", self.border_edit)
        fl1.addRow("QSS состояние:", self.qss_state_combo)
        fl1.addRow("QSS правила:", self.qss_state_edit)
        sc1.setWidget(p_dec)
        tabs.addTab(sc1, "1. Decorator & CSS")

        # === Слой 2: Animator (раздельно hover / click / show) ===
        p_ani = QWidget()
        fl2 = QFormLayout(p_ani)
        fl2.setContentsMargins(12, 12, 12, 12)
        self.chk_use_anim = QCheckBox("Включить TauAnimator", p_ani); self.chk_use_anim.setChecked(True)
        self.hover_eff_combo = QComboBox(p_ani); self.hover_eff_combo.addItems(["none", "glow", "lift", "fade", "pulse"])
        self.hover_dur_spin = QSpinBox(p_ani); self.hover_dur_spin.setRange(20, 2000); self.hover_dur_spin.setValue(180)
        self.click_eff_combo = QComboBox(p_ani); self.click_eff_combo.addItems(["none", "pulse", "shake", "fade"])
        self.click_dur_spin = QSpinBox(p_ani); self.click_dur_spin.setRange(20, 2000); self.click_dur_spin.setValue(150)
        self.show_eff_combo = QComboBox(p_ani); self.show_eff_combo.addItems(["none", "fade", "pulse"])
        self.show_dur_spin = QSpinBox(p_ani); self.show_dur_spin.setRange(20, 2000); self.show_dur_spin.setValue(220)
        self.anim_easing_combo = QComboBox(p_ani); self.anim_easing_combo.addItems(["OutCubic", "OutQuart", "OutBack", "InOutQuad", "Linear"])
        self.anim_int_spin = QDoubleSpinBox(p_ani); self.anim_int_spin.setRange(0.2, 2.0); self.anim_int_spin.setSingleStep(0.1); self.anim_int_spin.setValue(1.0)

        anim_test_row = QHBoxLayout()
        btn_t_hover = TauButton("Тест Hover", p_ani, size="sm")
        btn_t_click = TauButton("Тест Click", p_ani, size="sm")
        btn_t_show = TauButton("Тест Show", p_ani, size="sm")
        btn_t_hover.clicked.connect(lambda: self._stage_animator and self._stage_animator.play_preset(self._stage_animator.hover_preset))
        btn_t_click.clicked.connect(lambda: self._stage_animator and self._stage_animator.play_preset(self._stage_animator.click_preset))
        btn_t_show.clicked.connect(lambda: self._stage_animator and self._stage_animator.play_preset(self._stage_animator.show_preset))
        anim_test_row.addWidget(btn_t_hover)
        anim_test_row.addWidget(btn_t_click)
        anim_test_row.addWidget(btn_t_show)

        fl2.addRow(self.chk_use_anim)
        fl2.addRow("При наведении (hover):", self.hover_eff_combo)
        fl2.addRow("Длительность hover (мс):", self.hover_dur_spin)
        fl2.addRow("При клике (click):", self.click_eff_combo)
        fl2.addRow("Длительность click (мс):", self.click_dur_spin)
        fl2.addRow("При появлении (show):", self.show_eff_combo)
        fl2.addRow("Длительность show (мс):", self.show_dur_spin)
        fl2.addRow("Кривая (QEasingCurve):", self.anim_easing_combo)
        fl2.addRow("Интенсивность:", self.anim_int_spin)
        fl2.addRow(anim_test_row)
        tabs.addTab(p_ani, "2. Animator")

        # === Слой 3: Compositor ===
        p_cmp = QWidget()
        fl3 = QFormLayout(p_cmp)
        fl3.setContentsMargins(12, 12, 12, 12)
        self.chk_use_comp = QCheckBox("Включить TauCompositor", p_cmp); self.chk_use_comp.setChecked(True)
        self.click_sound_combo = QComboBox(p_cmp); self.click_sound_combo.addItems(["", "click", "expand", "collapse", "success", "error"])
        self.hover_sound_combo = QComboBox(p_cmp); self.hover_sound_combo.addItems(["", "click", "expand", "collapse"])
        fl3.addRow(self.chk_use_comp)
        fl3.addRow("Звук при клике:", self.click_sound_combo)
        fl3.addRow("Звук при наведении:", self.hover_sound_combo)
        tabs.addTab(p_cmp, "3. Compositor")

        # === Слой 4 & 6: Orchestrator (Нативные Qt сигналы, кастомные сигналы/слоты, Wiring) & Data ===
        sc4 = QScrollArea()
        sc4.setWidgetResizable(True)
        p_orc = QWidget()
        fl4 = QFormLayout(p_orc)
        fl4.setContentsMargins(12, 12, 12, 12)
        self.chk_use_orc = QCheckBox("Включить TauOrchestrator", p_orc); self.chk_use_orc.setChecked(True)
        self.chk_checkable = QCheckBox("Переключаемое состояние (checkable)", p_orc)

        act_ic_row = QHBoxLayout()
        self.active_icon_edit = QLineEdit("", p_orc)
        btn_pick_act = TauButton("...", p_orc, size="sm")
        btn_pick_act.setFixedWidth(36)
        btn_pick_act.clicked.connect(lambda: self._open_icon_picker(self.active_icon_edit))
        act_ic_row.addWidget(self.active_icon_edit, 1)
        act_ic_row.addWidget(btn_pick_act)

        self.native_sigs_view = QPlainTextEdit(p_orc)
        self.native_sigs_view.setReadOnly(True)
        self.native_sigs_view.setMaximumHeight(80)

        self.signals_edit = QLineEdit("", p_orc); self.signals_edit.setPlaceholderText("state_changed:bool, value_ready:str")
        self.slots_edit = QPlainTextEdit(p_orc); self.slots_edit.setMaximumHeight(75)
        self.slots_edit.setPlaceholderText("По одному слоту на строку: on_activate(bool) -> self.set_tau_state('active', arg0)")
        self.wiring_edit = QPlainTextEdit(p_orc); self.wiring_edit.setMaximumHeight(75)
        self.wiring_edit.setPlaceholderText("Связи (сигнал -> слот/sound:/anim:): toggled -> on_activate")
        self.chk_use_med = QCheckBox("Подключить TauDataMediator (Слой 6)", p_orc)

        fl4.addRow(self.chk_use_orc)
        fl4.addRow(self.chk_checkable)
        fl4.addRow("Активная иконка:", act_ic_row)
        fl4.addRow("Нативные Qt-сигналы:", self.native_sigs_view)
        fl4.addRow("Новые сигналы:", self.signals_edit)
        fl4.addRow("Новые слоты (@pyqtSlot):", self.slots_edit)
        fl4.addRow("Связи (Wiring):", self.wiring_edit)
        fl4.addRow(self.chk_use_med)
        sc4.setWidget(p_orc)
        tabs.addTab(sc4, "4. Signals & Slots")

        # Подписка на мгновенное обновление сцены и кода
        for w in (
            self.base_cls_combo, self.variant_combo, self.shape_combo, self.grad_kind_combo,
            self.hover_eff_combo, self.click_eff_combo, self.show_eff_combo,
            self.anim_easing_combo, self.click_sound_combo, self.hover_sound_combo,
        ):
            w.currentIndexChanged.connect(self._rebuild_stage_and_code)
        for w in (
            self.text_edit, self.icon_edit, self.grad_c1_edit, self.grad_c2_edit,
            self.bg_edit, self.fg_edit, self.border_edit, self.active_icon_edit, self.signals_edit,
        ):
            w.textChanged.connect(self._rebuild_stage_and_code)
        for w in (self.slots_edit, self.wiring_edit):
            w.textChanged.connect(self._rebuild_stage_and_code)
        for w in (
            self.icon_size_spin, self.w_spin, self.h_spin, self.rad_spin, self.grad_angle_spin,
            self.hover_dur_spin, self.click_dur_spin, self.show_dur_spin, self.anim_int_spin,
        ):
            w.valueChanged.connect(self._rebuild_stage_and_code)
        for w in (self.chk_icon_only, self.chk_use_anim, self.chk_use_comp, self.chk_use_orc, self.chk_checkable, self.chk_use_med):
            w.toggled.connect(self._rebuild_stage_and_code)

        self.shape_combo.currentTextChanged.connect(self._on_shape_changed)
        return tabs

    def _open_icon_picker(self, target_edit: QLineEdit) -> None:
        dlg = TauIconPickerDialog(target_edit.text().strip(), self)
        if dlg.exec():
            target_edit.setText(dlg.selected_icon)

    def _on_qss_state_switched(self, state_name: str) -> None:
        self._updating_ui = True
        self.qss_state_edit.setPlainText(getattr(self._state_qss_cache, state_name, ""))
        self._updating_ui = False

    def _on_qss_state_text_changed(self) -> None:
        if self._updating_ui:
            return
        st = self.qss_state_combo.currentText()
        setattr(self._state_qss_cache, st, self.qss_state_edit.toPlainText().strip())
        self._rebuild_stage_and_code()

    def _on_shape_changed(self, shape: str) -> None:
        if self._updating_ui:
            return
        if shape == "round":
            self._updating_ui = True
            if self.w_spin.value() == 0 or self.h_spin.value() == 0:
                self.w_spin.setValue(48)
                self.h_spin.setValue(48)
            self.rad_spin.setValue(min(self.w_spin.value(), self.h_spin.value()) // 2)
            self._updating_ui = False
            self._rebuild_stage_and_code()

    def _on_pick_base_widget(self, item: QListWidgetItem) -> None:
        cls_name = item.data(Qt.ItemDataRole.UserRole)
        if not cls_name:
            return
        default_tau_name = "TauCustom" + cls_name.lstrip("Q")
        self.load_blueprint(
            TauComponentBlueprint(
                class_name=default_tau_name,
                base_qt_class=cls_name,
                text="Кнопка" if cls_name == "QPushButton" else ("Текст" if cls_name in ("QLabel", "QCheckBox") else "Введите текст..."),
                default_variant="accent" if cls_name == "QPushButton" else "default",
                default_shape="rect",
                width_px=0,
                height_px=0,
                border_radius=-1,
            )
        )

    def _on_pick_library_item(self, item: QListWidgetItem) -> None:
        bp = item.data(Qt.ItemDataRole.UserRole)
        if isinstance(bp, TauComponentBlueprint):
            self.load_blueprint(bp)
            self.stage_log.appendPlainText(f"[Library] Загружен компонент {bp.class_name}")

    def load_blueprint(self, bp: TauComponentBlueprint) -> None:
        """Загружает ``TauComponentBlueprint`` во все поля инспектора и обновляет сцену."""
        self._updating_ui = True
        self._state_qss_cache = bp.state_qss.model_copy(deep=True)
        self.class_name_edit.setText(bp.class_name)
        idx = self.base_cls_combo.findText(bp.base_qt_class)
        if idx >= 0:
            self.base_cls_combo.setCurrentIndex(idx)
        self.text_edit.setText(bp.text)
        self.icon_edit.setText(bp.icon_name)
        self.active_icon_edit.setText(bp.active_icon_name)
        self.icon_size_spin.setValue(bp.icon_size_px)
        self.chk_icon_only.setChecked(bp.icon_only)
        self.variant_combo.setCurrentText(bp.default_variant)
        self.shape_combo.setCurrentText(bp.default_shape)
        self.w_spin.setValue(bp.width_px)
        self.h_spin.setValue(bp.height_px)
        self.rad_spin.setValue(bp.border_radius)
        self.grad_kind_combo.setCurrentText(bp.gradient.kind)
        self.grad_c1_edit.setText(bp.gradient.color_start)
        self.grad_c2_edit.setText(bp.gradient.color_end)
        self.grad_angle_spin.setValue(bp.gradient.angle_deg)
        self.bg_edit.setText(bp.custom_bg)
        self.fg_edit.setText(bp.custom_fg)
        self.border_edit.setText(bp.custom_border)
        self.qss_state_edit.setPlainText(getattr(self._state_qss_cache, self.qss_state_combo.currentText(), ""))

        self.chk_use_anim.setChecked(bp.use_animator)
        self.hover_eff_combo.setCurrentText(bp.hover_effect)
        self.hover_dur_spin.setValue(bp.hover_duration_ms)
        self.click_eff_combo.setCurrentText(bp.click_effect)
        self.click_dur_spin.setValue(bp.click_duration_ms)
        self.show_eff_combo.setCurrentText(bp.show_effect)
        self.show_dur_spin.setValue(bp.show_duration_ms)
        self.anim_easing_combo.setCurrentText(bp.anim_easing)
        self.anim_int_spin.setValue(bp.anim_intensity)

        self.chk_use_comp.setChecked(bp.use_compositor)
        self.click_sound_combo.setCurrentText(bp.click_sound)
        self.hover_sound_combo.setCurrentText(bp.hover_sound)

        self.chk_use_orc.setChecked(bp.use_orchestrator)
        self.chk_checkable.setChecked(bp.checkable)
        self.chk_use_med.setChecked(bp.use_data_mediator)
        self.signals_edit.setText(", ".join(f"{s.name}:{';'.join(s.arg_types)}" if s.arg_types else s.name for s in bp.signals))
        self.slots_edit.setPlainText("\n".join(f"{s.name}({', '.join(s.arg_types)}) -> {s.body}" for s in bp.slots))
        self.wiring_edit.setPlainText("\n".join(f"{w.source_signal} -> {w.target_action}" for w in bp.wiring))
        self._updating_ui = False
        self._rebuild_stage_and_code()

    def build_blueprint(self) -> TauComponentBlueprint:
        """Собирает ``TauComponentBlueprint`` со всеми настройками слоёв."""
        sigs: List[TauSignalSpec] = []
        for chunk in self.signals_edit.text().split(","):
            chunk = chunk.strip()
            if not chunk:
                continue
            if ":" in chunk:
                n, t = chunk.split(":", 1)
                sigs.append(TauSignalSpec(name=n.strip(), arg_types=[a.strip() for a in t.split(";") if a.strip()]))
            else:
                sigs.append(TauSignalSpec(name=chunk))

        slots: List[TauSlotSpec] = []
        for line in self.slots_edit.toPlainText().splitlines():
            line = line.strip()
            if not line:
                continue
            body = "pass"
            head = line
            if "->" in line:
                head, body = [x.strip() for x in line.split("->", 1)]
            if "(" in head and head.endswith(")"):
                sname, args_raw = head[:-1].split("(", 1)
                arg_types = [a.strip() for a in args_raw.split(",") if a.strip()]
            else:
                sname, arg_types = head, []
            if sname.strip():
                slots.append(TauSlotSpec(name=sname.strip(), arg_types=arg_types, body=body or "pass"))

        wiring: List[TauWiringRule] = []
        for line in self.wiring_edit.toPlainText().splitlines():
            line = line.strip()
            if "->" in line:
                src, dst = [x.strip() for x in line.split("->", 1)]
                if src and dst:
                    wiring.append(TauWiringRule(source_signal=src, target_action=dst))

        return TauComponentBlueprint(
            class_name=self.class_name_edit.text().strip() or "TauCustomWidget",
            base_qt_class=self.base_cls_combo.currentText(),
            text=self.text_edit.text(),
            icon_name=self.icon_edit.text().strip(),
            active_icon_name=self.active_icon_edit.text().strip(),
            icon_size_px=self.icon_size_spin.value(),
            icon_only=self.chk_icon_only.isChecked(),
            default_variant=self.variant_combo.currentText(),
            default_shape=self.shape_combo.currentText(),
            width_px=self.w_spin.value(),
            height_px=self.h_spin.value(),
            border_radius=self.rad_spin.value(),
            custom_bg=self.bg_edit.text().strip(),
            custom_fg=self.fg_edit.text().strip(),
            custom_border=self.border_edit.text().strip(),
            gradient=TauGradientSpec(
                kind=self.grad_kind_combo.currentText(),
                color_start=self.grad_c1_edit.text().strip() or "#3B82F6",
                color_end=self.grad_c2_edit.text().strip() or "#8B5CF6",
                angle_deg=self.grad_angle_spin.value(),
            ),
            state_qss=self._state_qss_cache.model_copy(deep=True),
            use_decorator=True,
            use_animator=self.chk_use_anim.isChecked(),
            hover_effect=self.hover_eff_combo.currentText(),
            hover_duration_ms=self.hover_dur_spin.value(),
            click_effect=self.click_eff_combo.currentText(),
            click_duration_ms=self.click_dur_spin.value(),
            show_effect=self.show_eff_combo.currentText(),
            show_duration_ms=self.show_dur_spin.value(),
            anim_easing=self.anim_easing_combo.currentText(),
            anim_intensity=self.anim_int_spin.value(),
            use_compositor=self.chk_use_comp.isChecked(),
            click_sound=self.click_sound_combo.currentText(),
            hover_sound=self.hover_sound_combo.currentText(),
            use_orchestrator=self.chk_use_orc.isChecked(),
            checkable=self.chk_checkable.isChecked(),
            signals=sigs,
            slots=slots,
            wiring=wiring,
            use_data_mediator=self.chk_use_med.isChecked(),
        )

    def _rebuild_stage_and_code(self) -> None:
        if self._updating_ui:
            return
        bp = self.build_blueprint()
        qss_compiled = compile_blueprint_qss(bp, target_selector=bp.base_qt_class)
        self.code_preview.setPlainText(TauGenerator.render_component_code(bp))
        self.qss_preview.setPlainText(qss_compiled or "/* Используются только токены активной темы */")

        while self.stage_layout.count():
            item = self.stage_layout.takeAt(0)
            w = item.widget() if item else None
            if w is not None:
                w.deleteLater()

        cls_map = {
            "QPushButton": QPushButton,
            "QLineEdit": QLineEdit,
            "QLabel": QLabel,
            "QSlider": lambda p: QSlider(Qt.Orientation.Horizontal, p),
            "QCheckBox": QCheckBox,
            "QFrame": QFrame,
        }
        factory = cls_map.get(bp.base_qt_class, QPushButton)
        w = factory(self.stage_container)

        # Показываем нативные Qt-сигналы выбранного базового класса
        self.native_sigs_view.setPlainText(", ".join(introspect_qt_signals(w)))

        if isinstance(w, (QPushButton, QLabel, QCheckBox)):
            w.setText("" if bp.icon_only else bp.text)
        elif isinstance(w, QLineEdit):
            w.setPlaceholderText(bp.text)
        elif isinstance(w, QFrame):
            w.setProperty("tauSurface", "true")
            if bp.width_px == 0:
                w.setMinimumSize(180, 90)

        if isinstance(w, QPushButton):
            w.setCursor(Qt.CursorShape.PointingHandCursor)
            w.setCheckable(bp.checkable)
            if bp.icon_name:
                c = TauThemeEngine.instance().current_theme.colors
                ic_color = c.accent_text if bp.default_variant in ("accent", "primary") else c.text
                w.setIcon(resolve_tau_icon(w, bp.icon_name, ic_color))
                w.setIconSize(QSize(bp.icon_size_px, bp.icon_size_px))

        if bp.width_px > 0 and bp.height_px > 0:
            w.setFixedSize(bp.width_px, bp.height_px)
        elif bp.width_px > 0:
            w.setFixedWidth(bp.width_px)
        elif bp.height_px > 0:
            w.setFixedHeight(bp.height_px)
        elif bp.default_shape == "round":
            w.setFixedSize(48, 48)

        TauDecorator.decorate(w, component=bp.class_name, variant=bp.default_variant, shape=bp.default_shape)
        if qss_compiled:
            w.setStyleSheet(qss_compiled)

        self._stage_animator = TauAnimator(
            w,
            hover_preset=TauAnimationPreset(name=bp.hover_effect, duration_ms=bp.hover_duration_ms, easing=bp.anim_easing, intensity=bp.anim_intensity),
            click_preset=TauAnimationPreset(name=bp.click_effect, duration_ms=bp.click_duration_ms, easing=bp.anim_easing, intensity=bp.anim_intensity),
            show_preset=TauAnimationPreset(name=bp.show_effect, duration_ms=bp.show_duration_ms, easing=bp.anim_easing, intensity=bp.anim_intensity),
        )

        if isinstance(w, QPushButton):
            def _on_stage_click(_chk=False, cur_bp=bp, target=w):
                if cur_bp.use_compositor and cur_bp.click_sound:
                    tones = {"click": 540.0, "expand": 640.0, "collapse": 390.0, "success": 760.0, "error": 220.0}
                    TauSoundEngine.instance().play_tone(tones.get(cur_bp.click_sound, 540.0), 0.07)
                if cur_bp.checkable and cur_bp.icon_name:
                    ic = (cur_bp.active_icon_name or cur_bp.icon_name) if target.isChecked() else cur_bp.icon_name
                    c = TauThemeEngine.instance().current_theme.colors
                    ic_color = c.accent_text if cur_bp.default_variant in ("accent", "primary") else c.text
                    target.setIcon(resolve_tau_icon(target, ic, ic_color))
                self.stage_log.appendPlainText(
                    f"[Stage] click on {cur_bp.class_name} (checked={target.isChecked() if target.isCheckable() else 'n/a'})"
                )

            w.clicked.connect(_on_stage_click)

        self._stage_widget = w
        self.stage_layout.addWidget(w, 0, Qt.AlignmentFlag.AlignCenter)

    def save_current_component(self) -> tuple[Path, Path]:
        """Сохраняет настроенный компонент в библиотеку (``.py`` + ``.taucomp.json``)."""
        bp = self.build_blueprint()
        py_path, spec_path = TauGenerator.generate_files(bp, self.library_dir)
        self.refresh_library()
        self.stage_log.appendPlainText(f"[Saved] {bp.class_name} -> {py_path.name}")
        self.component_saved.emit(bp.class_name, str(py_path))
        return py_path, spec_path

    def refresh_library(self) -> None:
        """Перечитывает сохранённые компоненты из директории библиотеки."""
        self.lib_list.clear()
        for bp, _spec in TauGenerator.list_library(self.library_dir):
            item = QListWidgetItem(f"{bp.class_name} ({bp.base_qt_class})")
            item.setData(Qt.ItemDataRole.UserRole, bp)
            self.lib_list.addItem(item)
