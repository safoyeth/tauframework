# -*- coding: utf-8 -*-
"""TauWorkbench — интерактивный станок конструирования виджетов Tau из базовых элементов Qt по 7 слоям."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from PyQt6.QtCore import QSize, Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QSlider,
    QSpinBox,
    QSplitter,
    QTabWidget,
    QVBoxLayout,
    QWidget,
    QFrame,
)

from tau.animator.animator import TauAnimationPreset, TauAnimator
from tau.compositor.sound_engine import TauSoundEngine
from tau.decorator.decorator import TauDecorator
from tau.decorator.theme_engine import TauThemeEngine
from tau.foundation.icons import TauIconEngine
from tau.inspector.generator import TauComponentBlueprint, TauGenerator, TauSignalSpec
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


class TauWorkbench(QWidget):
    """Интерактивный конструктор виджетов: выбор базового Qt -> настройка 7 слоёв -> сохранение в библиотеку.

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

        root = QHBoxLayout(self)
        root.setContentsMargins(10, 10, 10, 10)
        root.setSpacing(10)

        splitter = QSplitter(Qt.Orientation.Horizontal, self)
        splitter.addWidget(self._build_left_palette())
        splitter.addWidget(self._build_center_stage())
        splitter.addWidget(self._build_right_layers())
        splitter.setSizes([230, 540, 420])
        root.addWidget(splitter)

        self.refresh_library()
        # Стартовый пресет — сразу показываем пример создания круглой кнопки TauRoundButton из QPushButton
        self.load_blueprint(
            TauComponentBlueprint(
                class_name="TauRoundButton",
                base_qt_class="QPushButton",
                text="+",
                icon_name="fa5s.plus",
                icon_only=True,
                default_variant="accent",
                default_shape="round",
                width_px=48,
                height_px=48,
                border_radius=24,
                click_sound="click",
                click_effect="pulse",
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

    # --- Центральная часть: Имя, Живая сцена (Live Stage), Код и Лог ---
    def _build_center_stage(self) -> QWidget:
        col = QWidget(self)
        lay = QVBoxLayout(col)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(10)

        # Панель сохранения
        top_bar = TauSurface(col, elevation="elevated")
        tl = QHBoxLayout(top_bar)
        tl.setContentsMargins(12, 8, 12, 8)
        tl.addWidget(TauLabel("Имя нового компонента:", top_bar, role="body2", muted=True))
        self.class_name_edit = QLineEdit("TauRoundButton", top_bar)
        self.class_name_edit.textChanged.connect(self._rebuild_stage_and_code)
        self.btn_save_comp = TauButton("Сохранить в библиотеку", top_bar, icon_name="fa5s.save", variant="accent", size="sm")
        self.btn_save_comp.clicked.connect(self.save_current_component)
        tl.addWidget(self.class_name_edit, 1)
        tl.addWidget(self.btn_save_comp)
        lay.addWidget(top_bar)

        # Живая сцена
        stage_card = TauSurface(col)
        sl = QVBoxLayout(stage_card)
        sl.setContentsMargins(16, 16, 16, 16)
        sl.addWidget(TauLabel("Живая сцена (Live Stage) — кликайте и тестируйте прямо здесь", stage_card, role="caption", muted=True))
        self.stage_container = QWidget(stage_card)
        self.stage_layout = QVBoxLayout(self.stage_container)
        self.stage_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.stage_container.setMinimumHeight(200)
        sl.addWidget(self.stage_container, 1)
        lay.addWidget(stage_card, 2)

        # Код + Лог событий
        bottom_tabs = QTabWidget(col)
        self.code_preview = QPlainTextEdit(bottom_tabs)
        self.code_preview.setReadOnly(True)
        self.stage_log = QPlainTextEdit(bottom_tabs)
        self.stage_log.setReadOnly(True)
        bottom_tabs.addTab(self.code_preview, "Python-код (TauInspector.generator)")
        bottom_tabs.addTab(self.stage_log, "Лог событий сцены")
        lay.addWidget(bottom_tabs, 2)
        return col

    # --- Правая панель: Инспектор 7 слоёв ---
    def _build_right_layers(self) -> QWidget:
        tabs = QTabWidget(self)

        # Слой 1: Decorator
        p_dec = QWidget()
        fl1 = QFormLayout(p_dec)
        fl1.setContentsMargins(12, 12, 12, 12)
        self.base_cls_combo = QComboBox(p_dec)
        for cls_name, _ in BASE_QT_WIDGETS:
            self.base_cls_combo.addItem(cls_name)
        self.text_edit = QLineEdit("+", p_dec)
        self.icon_edit = QLineEdit("fa5s.plus", p_dec)
        self.chk_icon_only = QCheckBox("Только иконка (скрыть текст)", p_dec)
        self.variant_combo = QComboBox(p_dec)
        self.variant_combo.addItems(["default", "accent", "success", "warning", "error", "info"])
        self.shape_combo = QComboBox(p_dec)
        self.shape_combo.addItems(["rect", "pill", "square", "round"])
        self.w_spin = QSpinBox(p_dec); self.w_spin.setRange(0, 600); self.w_spin.setSpecialValueText("Авто")
        self.h_spin = QSpinBox(p_dec); self.h_spin.setRange(0, 400); self.h_spin.setSpecialValueText("Авто")
        self.rad_spin = QSpinBox(p_dec); self.rad_spin.setRange(-1, 200); self.rad_spin.setSpecialValueText("Из темы")
        self.bg_edit = QLineEdit("", p_dec); self.bg_edit.setPlaceholderText("#HEX (пусто = из темы)")
        self.fg_edit = QLineEdit("", p_dec); self.fg_edit.setPlaceholderText("#HEX (пусто = из темы)")
        self.border_edit = QLineEdit("", p_dec); self.border_edit.setPlaceholderText("#HEX (пусто = из темы)")
        self.qss_edit = QLineEdit("", p_dec); self.qss_edit.setPlaceholderText("Доп. QSS свойства...")

        fl1.addRow("Базовый Qt:", self.base_cls_combo)
        fl1.addRow("Текст / Placeholder:", self.text_edit)
        fl1.addRow("Иконка (qtawesome):", self.icon_edit)
        fl1.addRow("", self.chk_icon_only)
        fl1.addRow("Вариант цвета:", self.variant_combo)
        fl1.addRow("Форма (shape):", self.shape_combo)
        fl1.addRow("Ширина (px):", self.w_spin)
        fl1.addRow("Высота (px):", self.h_spin)
        fl1.addRow("Радиус (px):", self.rad_spin)
        fl1.addRow("Свой фон:", self.bg_edit)
        fl1.addRow("Свой текст:", self.fg_edit)
        fl1.addRow("Своя рамка:", self.border_edit)
        fl1.addRow("Custom QSS:", self.qss_edit)
        tabs.addTab(p_dec, "1. Decorator")

        # Слой 2: Animator
        p_ani = QWidget()
        fl2 = QFormLayout(p_ani)
        fl2.setContentsMargins(12, 12, 12, 12)
        self.chk_use_anim = QCheckBox("Включить TauAnimator", p_ani); self.chk_use_anim.setChecked(True)
        self.click_eff_combo = QComboBox(p_ani); self.click_eff_combo.addItems(["none", "pulse", "fade"])
        self.anim_dur_spin = QSpinBox(p_ani); self.anim_dur_spin.setRange(20, 2000); self.anim_dur_spin.setValue(160)
        self.anim_easing_combo = QComboBox(p_ani); self.anim_easing_combo.addItems(["OutCubic", "OutQuart", "OutBack", "InOutQuad", "Linear"])
        btn_test_anim = TauButton("Проиграть анимацию на сцене", p_ani, icon_name="fa5s.play", size="sm")
        btn_test_anim.clicked.connect(self._play_stage_anim)
        fl2.addRow(self.chk_use_anim)
        fl2.addRow("Эффект при клике:", self.click_eff_combo)
        fl2.addRow("Длительность (мс):", self.anim_dur_spin)
        fl2.addRow("Кривая:", self.anim_easing_combo)
        fl2.addRow(btn_test_anim)
        tabs.addTab(p_ani, "2. Animator")

        # Слой 3: Compositor
        p_cmp = QWidget()
        fl3 = QFormLayout(p_cmp)
        fl3.setContentsMargins(12, 12, 12, 12)
        self.chk_use_comp = QCheckBox("Включить TauCompositor", p_cmp); self.chk_use_comp.setChecked(True)
        self.click_sound_combo = QComboBox(p_cmp)
        self.click_sound_combo.addItems(["", "click", "expand", "collapse", "success", "error"])
        fl3.addRow(self.chk_use_comp)
        fl3.addRow("Звук при клике:", self.click_sound_combo)
        tabs.addTab(p_cmp, "3. Compositor")

        # Слой 4 & 6: Orchestrator & DataMediator
        p_orc = QWidget()
        fl4 = QFormLayout(p_orc)
        fl4.setContentsMargins(12, 12, 12, 12)
        self.chk_use_orc = QCheckBox("Включить TauOrchestrator", p_orc); self.chk_use_orc.setChecked(True)
        self.chk_checkable = QCheckBox("Переключаемое состояние (checkable)", p_orc)
        self.active_icon_edit = QLineEdit("", p_orc); self.active_icon_edit.setPlaceholderText("Иконка в активном состоянии (напр. fa5s.check)")
        self.signals_edit = QLineEdit("", p_orc); self.signals_edit.setPlaceholderText("state_changed:bool, value_ready:str")
        self.chk_use_med = QCheckBox("Подключить TauDataMediator", p_orc)
        fl4.addRow(self.chk_use_orc)
        fl4.addRow(self.chk_checkable)
        fl4.addRow("Активная иконка:", self.active_icon_edit)
        fl4.addRow("Новые сигналы:", self.signals_edit)
        fl4.addRow(self.chk_use_med)
        tabs.addTab(p_orc, "4. Orchestrator & Data")

        # Подключаем мгновенное обновление сцены на любое изменение
        for w in (
            self.base_cls_combo, self.variant_combo, self.shape_combo,
            self.click_eff_combo, self.anim_easing_combo, self.click_sound_combo,
        ):
            w.currentIndexChanged.connect(self._rebuild_stage_and_code)
        for w in (self.text_edit, self.icon_edit, self.bg_edit, self.fg_edit, self.border_edit, self.qss_edit, self.active_icon_edit, self.signals_edit):
            w.textChanged.connect(self._rebuild_stage_and_code)
        for w in (self.w_spin, self.h_spin, self.rad_spin, self.anim_dur_spin):
            w.valueChanged.connect(self._rebuild_stage_and_code)
        for w in (self.chk_icon_only, self.chk_use_anim, self.chk_use_comp, self.chk_use_orc, self.chk_checkable, self.chk_use_med):
            w.toggled.connect(self._rebuild_stage_and_code)

        # Автоподстройка квадрата/радиуса при выборе shape == "round"
        self.shape_combo.currentTextChanged.connect(self._on_shape_changed)
        return tabs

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
        self.class_name_edit.setText(bp.class_name)
        idx = self.base_cls_combo.findText(bp.base_qt_class)
        if idx >= 0:
            self.base_cls_combo.setCurrentIndex(idx)
        self.text_edit.setText(bp.text)
        self.icon_edit.setText(bp.icon_name)
        self.active_icon_edit.setText(bp.active_icon_name)
        self.chk_icon_only.setChecked(bp.icon_only)
        self.variant_combo.setCurrentText(bp.default_variant)
        self.shape_combo.setCurrentText(bp.default_shape)
        self.w_spin.setValue(bp.width_px)
        self.h_spin.setValue(bp.height_px)
        self.rad_spin.setValue(bp.border_radius)
        self.bg_edit.setText(bp.custom_bg)
        self.fg_edit.setText(bp.custom_fg)
        self.border_edit.setText(bp.custom_border)
        self.qss_edit.setText(bp.custom_qss)
        self.chk_use_anim.setChecked(bp.use_animator)
        self.click_eff_combo.setCurrentText(bp.click_effect)
        self.anim_dur_spin.setValue(bp.anim_duration_ms)
        self.anim_easing_combo.setCurrentText(bp.anim_easing)
        self.chk_use_comp.setChecked(bp.use_compositor)
        self.click_sound_combo.setCurrentText(bp.click_sound)
        self.chk_use_orc.setChecked(bp.use_orchestrator)
        self.chk_checkable.setChecked(bp.checkable)
        self.chk_use_med.setChecked(bp.use_data_mediator)
        sig_str = ", ".join(
            f"{s.name}:{';'.join(s.arg_types)}" if s.arg_types else s.name for s in bp.signals
        )
        self.signals_edit.setText(sig_str)
        self._updating_ui = False
        self._rebuild_stage_and_code()

    def build_blueprint(self) -> TauComponentBlueprint:
        """Собирает текущий ``TauComponentBlueprint`` из контролов инспектора 7 слоёв."""
        sigs = []
        raw_s = self.signals_edit.text().strip()
        if raw_s:
            for chunk in raw_s.split(","):
                chunk = chunk.strip()
                if not chunk:
                    continue
                if ":" in chunk:
                    n, t = chunk.split(":", 1)
                    sigs.append(TauSignalSpec(name=n.strip(), arg_types=[a.strip() for a in t.split(";") if a.strip()]))
                else:
                    sigs.append(TauSignalSpec(name=chunk))

        return TauComponentBlueprint(
            class_name=self.class_name_edit.text().strip() or "TauCustomWidget",
            base_qt_class=self.base_cls_combo.currentText(),
            text=self.text_edit.text(),
            icon_name=self.icon_edit.text().strip(),
            active_icon_name=self.active_icon_edit.text().strip(),
            icon_only=self.chk_icon_only.isChecked(),
            default_variant=self.variant_combo.currentText(),
            default_shape=self.shape_combo.currentText(),
            width_px=self.w_spin.value(),
            height_px=self.h_spin.value(),
            border_radius=self.rad_spin.value(),
            custom_bg=self.bg_edit.text().strip(),
            custom_fg=self.fg_edit.text().strip(),
            custom_border=self.border_edit.text().strip(),
            custom_qss=self.qss_edit.text().strip(),
            use_decorator=True,
            use_animator=self.chk_use_anim.isChecked(),
            click_effect=self.click_eff_combo.currentText(),
            anim_duration_ms=self.anim_dur_spin.value(),
            anim_easing=self.anim_easing_combo.currentText(),
            use_compositor=self.chk_use_comp.isChecked(),
            click_sound=self.click_sound_combo.currentText(),
            use_orchestrator=self.chk_use_orc.isChecked(),
            checkable=self.chk_checkable.isChecked(),
            signals=sigs,
            use_data_mediator=self.chk_use_med.isChecked(),
        )

    def _rebuild_stage_and_code(self) -> None:
        if self._updating_ui:
            return
        bp = self.build_blueprint()
        self.code_preview.setPlainText(TauGenerator.render_component_code(bp))

        # Очищаем предыдущий виджет на сцене
        while self.stage_layout.count():
            item = self.stage_layout.takeAt(0)
            w = item.widget() if item else None
            if w is not None:
                w.deleteLater()

        # Создаём живой виджет на сцене с применёнными слоями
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
                w.setIcon(TauIconEngine.instance().icon(bp.icon_name, ic_color))
                w.setIconSize(QSize(18, 18))

        if bp.width_px > 0 and bp.height_px > 0:
            w.setFixedSize(bp.width_px, bp.height_px)
        elif bp.width_px > 0:
            w.setFixedWidth(bp.width_px)
        elif bp.height_px > 0:
            w.setFixedHeight(bp.height_px)
        elif bp.default_shape == "round":
            w.setFixedSize(48, 48)

        TauDecorator.decorate(w, component=bp.class_name, variant=bp.default_variant, shape=bp.default_shape)

        style_parts = []
        if bp.border_radius >= 0:
            style_parts.append(f"border-radius: {bp.border_radius}px;")
        elif bp.default_shape == "round":
            style_parts.append(f"border-radius: {min(w.width(), w.height()) // 2}px;")
        if bp.custom_bg:
            style_parts.append(f"background-color: {bp.custom_bg};")
        if bp.custom_fg:
            style_parts.append(f"color: {bp.custom_fg};")
        if bp.custom_border:
            style_parts.append(f"border: 1px solid {bp.custom_border};")
        if bp.default_shape == "round":
            style_parts.append("padding: 0px;")
        if bp.custom_qss:
            style_parts.append(bp.custom_qss)
        if style_parts:
            w.setStyleSheet(" ".join(style_parts))

        self._stage_animator = TauAnimator(
            w,
            TauAnimationPreset(name=bp.click_effect, duration_ms=bp.anim_duration_ms, easing=bp.anim_easing),
        )

        if isinstance(w, QPushButton):
            def _on_stage_click(_chk=False, cur_bp=bp, target=w):
                if cur_bp.use_compositor and cur_bp.click_sound:
                    tones = {"click": 540.0, "expand": 640.0, "collapse": 390.0, "success": 760.0, "error": 220.0}
                    TauSoundEngine.instance().play_tone(tones.get(cur_bp.click_sound, 540.0), 0.07)
                if cur_bp.use_animator and cur_bp.click_effect != "none" and self._stage_animator:
                    self._stage_animator.play_fade_in()
                if cur_bp.checkable and cur_bp.icon_name:
                    ic = (cur_bp.active_icon_name or cur_bp.icon_name) if target.isChecked() else cur_bp.icon_name
                    c = TauThemeEngine.instance().current_theme.colors
                    ic_color = c.accent_text if cur_bp.default_variant in ("accent", "primary") else c.text
                    target.setIcon(TauIconEngine.instance().icon(ic, ic_color))
                self.stage_log.appendPlainText(
                    f"[Stage] click on {cur_bp.class_name} (checked={target.isChecked() if target.isCheckable() else 'n/a'})"
                )

            w.clicked.connect(_on_stage_click)

        self._stage_widget = w
        self.stage_layout.addWidget(w, 0, Qt.AlignmentFlag.AlignCenter)

    def _play_stage_anim(self) -> None:
        if self._stage_animator is not None:
            self._stage_animator.play_fade_in()

    def save_current_component(self) -> tuple[Path, Path]:
        """Сохраняет настроенный компонент в библиотеку (``.py`` + ``.taucomp.json``) и обновляет список."""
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
