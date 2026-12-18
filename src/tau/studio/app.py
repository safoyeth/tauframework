# -*- coding: utf-8 -*-
"""Tau Studio (Шаг 2 — Уровень 0 + Уровень 1): Gallery, Типографика, Темы, Animation/Sound Lab, Combinator Sandbox, Генератор и X-Ray."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Optional

from PyQt6.QtCore import Qt, QUrl
from PyQt6.QtGui import QDesktopServices, QKeySequence, QShortcut
from PyQt6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from tau.animator.animator import TauAnimationPreset, TauAnimator
from tau.compositor.sound_engine import TauSoundEngine
from tau.data_mediator.mediator import TauBadgeBinding, TauDataMediator
from tau.decorator.decorator import TauDecorator
from tau.decorator.theme_engine import TauThemeEngine
from tau.foundation.icons import TauIconEngine
from tau.foundation.tokens import BUILTIN_DESIGN_SYSTEMS, create_default_theme
from tau.foundation.typography import TauFontRegistry
from tau.inspector.inspector import TauComponentBlueprint, TauInspector, TauSignalSpec
from tau.widgets.atoms import TauBadge, TauButton, TauChip, TauIconButton, TauSlider, TauSwitch
from tau.widgets.combinators import TauButtonPanel
from tau.widgets.foundation import TauDivider, TauLabel, TauSurface
from tau.widgets.inputs import TauPasswordField, TauSearchField, TauSelectField, TauTextField
from tau.widgets.navigation import TauTabsWithBadges
from tau.studio.workbench import TauWorkbench


class TauStudioWindow(QMainWindow):
    """Главное окно Tau Studio (собрано на компонентах самого tau-framework)."""

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Tau Studio — Песочница и генератор tau-framework (Уровень 2)")
        self.resize(1240, 820)
        self.engine = TauThemeEngine.instance()

        central = QWidget(self)
        root = QVBoxLayout(central)
        root.setContentsMargins(14, 12, 14, 12)
        root.setSpacing(10)

        # Верхняя панель (быстрое переключение дизайн-системы, темы, звука и ссылка на гайдлайн)
        header = TauSurface(central, elevation="elevated")
        hl = QHBoxLayout(header)
        hl.setContentsMargins(14, 10, 14, 10)
        title = TauLabel("Tau Studio", header, role="h2")
        subtitle = TauLabel("7 слоёв | Уровень 0 + Уровень 1 + Уровень 2 (MUI Inputs и TauTabsWithBadges)", header, role="caption", muted=True)
        title_box = QVBoxLayout()
        title_box.setSpacing(2)
        title_box.addWidget(title)
        title_box.addWidget(subtitle)
        hl.addLayout(title_box)
        hl.addStretch()

        self.sound_switch = TauSwitch(header, checked=TauSoundEngine.instance().enabled, sound="")
        self.sound_switch.toggled.connect(self._on_sound_toggled)
        self.sound_lbl = TauLabel("Звук: ВКЛ", header, role="body2", muted=True)

        self.ds_combo = QComboBox(header)
        for ds_id, ds in BUILTIN_DESIGN_SYSTEMS.items():
            self.ds_combo.addItem(ds.name, ds_id)
        self.ds_combo.currentIndexChanged.connect(self._on_ds_or_mode_changed)

        self.mode_combo = QComboBox(header)
        self.mode_combo.addItem("Светлая", "light")
        self.mode_combo.addItem("Тёмная", "dark")
        self.mode_combo.currentIndexChanged.connect(self._on_ds_or_mode_changed)

        self.btn_guideline = TauButton("Гайдлайн", header, icon_name="fa5s.external-link-alt", size="sm")
        self.btn_guideline.clicked.connect(self._open_current_guideline)

        hl.addWidget(self.sound_lbl)
        hl.addWidget(self.sound_switch)
        hl.addSpacing(10)
        hl.addWidget(TauLabel("Дизайн-система:", header, role="body2", muted=True))
        hl.addWidget(self.ds_combo)
        hl.addWidget(self.mode_combo)
        hl.addWidget(self.btn_guideline)
        root.addWidget(header)

        # Вкладки студии (главная — живой Workbench конструктора виджетов)
        self.tabs = QTabWidget(central)
        self.workbench = TauWorkbench(parent=self.tabs)
        self.tabs.addTab(self.workbench, "1. Workbench (Конструктор)")
        self.tabs.addTab(self._build_gallery_tab(), "2. Gallery (Компоненты)")
        self.tabs.addTab(self._build_typography_tab(), "3. Типографика и шрифты")
        self.tabs.addTab(self._build_theme_tab(), "4. Конструктор тем & QSS")
        self.tabs.addTab(self._build_animator_tab(), "5. Animation Lab")
        self.tabs.addTab(self._build_sound_tab(), "6. Sound Lab")
        self.tabs.addTab(self._build_combinator_tab(), "7. Combinator & Data")
        self.tabs.addTab(self._build_xray_tab(), "8. X-Ray Инспектор")
        root.addWidget(self.tabs, 1)

        self.setCentralWidget(central)

        sc = QShortcut(QKeySequence("Ctrl+Shift+I"), self)
        sc.activated.connect(self._open_xray_tab)

        self.engine.apply_theme(self.engine.current_theme)
        self._refresh_theme_controls()
        self._refresh_xray()

    def _on_sound_toggled(self, enabled: bool) -> None:
        TauSoundEngine.instance().enabled = bool(enabled)
        self.sound_lbl.setText(f"Звук: {'ВКЛ' if enabled else 'ВЫКЛ'}")

    def _open_current_guideline(self) -> None:
        ds = BUILTIN_DESIGN_SYSTEMS.get(self.engine.current_theme.design_system)
        if ds and ds.guideline_url:
            QDesktopServices.openUrl(QUrl(ds.guideline_url))

    # --- Вкладка 1: Gallery (Витрина атомов Уровня 0 и Уровня 1) ---
    def _build_gallery_tab(self) -> QWidget:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        holder = QWidget()
        lay = QVBoxLayout(holder)
        lay.setContentsMargins(14, 14, 14, 14)
        lay.setSpacing(12)

        # Секция 1: TauButton и TauIconButton
        card_btn = TauSurface(holder)
        bl = QVBoxLayout(card_btn)
        bl.setContentsMargins(14, 14, 14, 14)
        bl.addWidget(TauLabel("TauButton & TauIconButton", card_btn, role="h3"))
        row1 = QHBoxLayout()
        for var, txt, icon in (
            ("default", "Default", "fa5s.cube"),
            ("accent", "Accent", "fa5s.check"),
            ("success", "Success", "fa5s.check-circle"),
            ("warning", "Warning", "fa5s.exclamation-triangle"),
            ("error", "Error", "fa5s.times-circle"),
            ("info", "Info Pill", "fa5s.info-circle"),
        ):
            b = TauButton(txt, card_btn, icon_name=icon, variant=var, shape="pill" if var == "info" else "rect")
            row1.addWidget(b)
        row1.addStretch()
        bl.addLayout(row1)

        row2 = QHBoxLayout()
        row2.addWidget(TauButton("Small", card_btn, variant="accent", size="sm"))
        row2.addWidget(TauButton("Medium", card_btn, variant="accent", size="md"))
        row2.addWidget(TauButton("Large", card_btn, variant="accent", size="lg"))
        row2.addWidget(TauButton("+", card_btn, variant="accent", shape="round"))
        ib1 = TauIconButton("fa5s.star", card_btn, active_icon_name="fa5s.heart", variant="info", shape="round", tooltip="Круглая кнопка-иконка")
        ib1.clicked.connect(lambda: ib1.set_active(not ib1.is_active()))
        ib2 = TauIconButton("fa5s.cog", card_btn, variant="default", shape="square", tooltip="Квадратная кнопка-иконка")
        row2.addWidget(ib1)
        row2.addWidget(ib2)
        row2.addStretch()
        bl.addLayout(row2)
        lay.addWidget(card_btn)

        # Секция 2: TauBadge и TauChip
        card_bc = TauSurface(holder)
        bcl = QVBoxLayout(card_bc)
        bcl.setContentsMargins(14, 14, 14, 14)
        bcl.addWidget(TauLabel("TauBadge & TauChip", card_bc, role="h3"))
        brow = QHBoxLayout()
        brow.addWidget(TauLabel("Бейджи:", card_bc, role="body2", muted=True))
        brow.addWidget(TauBadge(3, card_bc, variant="error"))
        brow.addWidget(TauBadge(12, card_bc, variant="warning"))
        brow.addWidget(TauBadge(140, card_bc, variant="accent"))
        brow.addWidget(TauBadge("NEW", card_bc, variant="success"))
        brow.addWidget(TauBadge(1, card_bc, variant="info", shape="dot"))
        brow.addStretch()
        bcl.addLayout(brow)

        crow = QHBoxLayout()
        crow.addWidget(TauLabel("Чипы:", card_bc, role="body2", muted=True))
        crow.addWidget(TauChip("Material 3", card_bc, icon_name="fa5s.palette", selectable=True))
        crow.addWidget(TauChip("FluxMonad", card_bc, icon_name="fa5s.stream", selectable=True))
        c_rm = TauChip("Удаляемый тег", card_bc, removable=True)
        c_rm.removed.connect(lambda _t: c_rm.hide())
        crow.addWidget(c_rm)
        crow.addStretch()
        bcl.addLayout(crow)
        lay.addWidget(card_bc)

        # Секция 3: TauSwitch и TauSlider
        card_ctrl = TauSurface(holder)
        cl = QVBoxLayout(card_ctrl)
        cl.setContentsMargins(14, 14, 14, 14)
        cl.addWidget(TauLabel("TauSwitch & TauSlider (предок будущего EggSlider)", card_ctrl, role="h3"))
        srow = QHBoxLayout()
        sw = TauSwitch(card_ctrl, checked=True)
        sw_lbl = TauLabel("Переключатель: ВКЛ", card_ctrl, role="body2")
        sw.toggled.connect(lambda on: sw_lbl.setText(f"Переключатель: {'ВКЛ' if on else 'ВЫКЛ'}"))
        srow.addWidget(sw)
        srow.addWidget(sw_lbl)
        srow.addSpacing(24)
        slider = TauSlider(Qt.Orientation.Horizontal, card_ctrl, minimum=0, maximum=100, value=65)
        sl_lbl = TauLabel("Значение: 65", card_ctrl, role="mono")
        slider.valueChanged.connect(lambda v: sl_lbl.setText(f"Значение: {v}"))
        srow.addWidget(slider, 1)
        srow.addWidget(sl_lbl)
        cl.addLayout(srow)
        lay.addWidget(card_ctrl)

        # Секция 4: Уровень 2 — Составные поля ввода MUI
        card_inp = TauSurface(holder)
        il = QVBoxLayout(card_inp)
        il.setContentsMargins(14, 14, 14, 14)
        il.setSpacing(10)
        il.addWidget(TauLabel("Уровень 2: Поля ввода MUI (TauTextField, TauSearchField, TauPasswordField, TauSelectField)", card_inp, role="h3"))
        irow1 = QHBoxLayout()
        tf_email = TauTextField("Email (Outlined + Regex)", card_inp, placeholder="user@example.com", start_icon="fa5s.envelope", helper_text="Проверка через TauInspector.validator", clearable=True)
        tf_email.set_validator_regex(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", "Введите корректный email")
        tf_search = TauSearchField("Поиск (MUI Search Input)", card_inp, placeholder="Поиск по номеру, пациенту или МО...")
        tf_pwd = TauPasswordField("Пароль (Filled)", card_inp, field_variant="filled")
        irow1.addWidget(tf_email, 1)
        irow1.addWidget(tf_search, 1)
        irow1.addWidget(tf_pwd, 1)
        il.addLayout(irow1)

        irow2 = QHBoxLayout()
        tf_std = TauTextField("Примечание (Standard)", card_inp, placeholder="Нижняя линия в стиле MUI Standard", field_variant="standard")
        sel = TauSelectField("Профиль (TauSelectField)", ["Анестезиология", "Хирургия", "Травматология", "Неврология"], card_inp, helper_text="Выбор из списка")
        irow2.addWidget(tf_std, 1)
        irow2.addWidget(sel, 1)
        il.addLayout(irow2)
        lay.addWidget(card_inp)

        # Секция 5: Уровень 2 — TauTabsWithBadges
        card_tabs = TauSurface(holder)
        tl = QVBoxLayout(card_tabs)
        tl.setContentsMargins(14, 14, 14, 14)
        tl.addWidget(TauLabel("Уровень 2: TauTabsWithBadges (вкладки с реактивными бейджами)", card_tabs, role="h3"))
        demo_tabs = TauTabsWithBadges(card_tabs, badge_layout="horizontal")
        demo_tabs.setMaximumHeight(130)
        t0 = demo_tabs.add_tau_tab(TauLabel("Оперативный мониторинг: бейджи экстренных и неотложных запросов.", demo_tabs, role="body2"), "Мониторинг", icon_name="fa5s.bell")
        t1 = demo_tabs.add_tau_tab(TauLabel("Контроль по номерам: активные запросы на контроле.", demo_tabs, role="body2"), "Контроль", icon_name="fa5s.list")
        demo_tabs.set_tab_badges(t0, [("urg", 2, "error", "pill"), ("nrm", 5, "warning", "pill")], hide_zero=False)
        demo_tabs.set_tab_badges(t1, [("ctrl", 7, "accent", "pill")], hide_zero=False)
        tl.addWidget(demo_tabs)
        lay.addWidget(card_tabs)

        lay.addStretch()
        scroll.setWidget(holder)
        return scroll

    # --- Вкладка 2: Типографика и шрифты ---
    def _build_typography_tab(self) -> QWidget:
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(12, 12, 12, 12)
        lay.setSpacing(10)

        ctrl = TauSurface(page, elevation="elevated")
        cl = QHBoxLayout(ctrl)
        self.font_combo = QComboBox(ctrl)
        fams = sorted(set(TauFontRegistry.instance().available_families()))
        self.font_combo.addItems(fams or ["Sans Serif"])
        cur_fam = self.engine.current_theme.typography.resolve_family()
        idx = self.font_combo.findText(cur_fam)
        if idx >= 0:
            self.font_combo.setCurrentIndex(idx)
        self.font_combo.currentTextChanged.connect(self._on_font_changed)

        btn_load_font = TauButton("Загрузить шрифт (.ttf / .otf)", ctrl, icon_name="fa5s.font", size="sm")
        btn_load_font.clicked.connect(self._on_load_font_file)

        self.rec_fonts_lbl = TauLabel("", ctrl, role="caption", muted=True)
        self.sample_input = QLineEdit("Съешь же ещё этих мягких французских булок, да выпей чаю — 0123456789", ctrl)
        self.sample_input.textChanged.connect(self._update_typography_samples)

        cl.addWidget(TauLabel("Шрифт:", ctrl, role="body2", muted=True))
        cl.addWidget(self.font_combo, 1)
        cl.addWidget(btn_load_font)
        lay.addWidget(ctrl)
        lay.addWidget(self.rec_fonts_lbl)
        lay.addWidget(self.sample_input)

        scroll = QScrollArea(page)
        scroll.setWidgetResizable(True)
        holder = TauSurface(scroll)
        hl = QVBoxLayout(holder)
        hl.setContentsMargins(16, 16, 16, 16)
        hl.setSpacing(10)

        self._typo_labels = []
        for role_name, spec in self.engine.current_theme.typography.roles.items():
            row = QWidget(holder)
            rl = QHBoxLayout(row)
            rl.setContentsMargins(0, 0, 0, 0)
            meta = TauLabel(f"{role_name} ({spec.size_pt}pt / w{spec.weight})", row, role="mono", muted=True)
            meta.setFixedWidth(180)
            lbl = TauLabel(self.sample_input.text(), row, role=role_name)
            lbl.setWordWrap(True)
            self._typo_labels.append((role_name, lbl))
            rl.addWidget(meta)
            rl.addWidget(lbl, 1)
            hl.addWidget(row)
            hl.addWidget(TauDivider(holder))
        hl.addStretch()
        scroll.setWidget(holder)
        lay.addWidget(scroll, 1)
        return page

    def _on_font_changed(self, fam: str) -> None:
        t = self.engine.current_theme.model_copy(deep=True)
        t.typography.font_family = fam
        self.engine.apply_theme(t)

    def _on_load_font_file(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Выберите шрифт", "", "Fonts (*.ttf *.otf)")
        if not path:
            return
        fams = TauFontRegistry.instance().register_font_file(path)
        if fams:
            for f in fams:
                if self.font_combo.findText(f) < 0:
                    self.font_combo.addItem(f)
            self.font_combo.setCurrentText(fams[0])
            QMessageBox.information(self, "Шрифт загружен", f"Добавлены семейства: {', '.join(fams)}")

    def _update_typography_samples(self, text: str) -> None:
        for role_name, lbl in self._typo_labels:
            spec = self.engine.current_theme.typography.roles[role_name]
            lbl.setText(text.upper() if spec.uppercase else text)

    # --- Вкладка 3: Конструктор тем & Custom QSS ---
    def _build_theme_tab(self) -> QWidget:
        page = QWidget()
        lay = QHBoxLayout(page)
        lay.setContentsMargins(12, 12, 12, 12)
        lay.setSpacing(12)

        left = TauSurface(page, elevation="elevated")
        fl = QFormLayout(left)
        fl.setContentsMargins(14, 14, 14, 14)

        self.ds_desc_lbl = TauLabel("", left, role="caption", muted=True)
        self.ds_desc_lbl.setWordWrap(True)
        self.ds_url_lbl = TauLabel("", left, role="caption")
        self.ds_url_lbl.setOpenExternalLinks(True)
        fl.addRow("Гайдлайн:", self.ds_desc_lbl)
        fl.addRow("Документация:", self.ds_url_lbl)

        self.accent_edit = QLineEdit(left)
        self.bg_edit = QLineEdit(left)
        self.surface_edit = QLineEdit(left)
        self.radius_spin = QSpinBox(left)
        self.radius_spin.setRange(0, 32)
        fl.addRow("Accent (#HEX):", self.accent_edit)
        fl.addRow("Background:", self.bg_edit)
        fl.addRow("Surface:", self.surface_edit)
        fl.addRow("Radius MD (px):", self.radius_spin)

        self.custom_qss_edit = QPlainTextEdit(left)
        self.custom_qss_edit.setPlaceholderText("/* Ваш Custom QSS поверх скомпилированной темы */")
        self.custom_qss_edit.setMaximumHeight(140)
        fl.addRow("Custom QSS:", self.custom_qss_edit)

        btn_row = QHBoxLayout()
        btn_apply = TauButton("Применить", left, variant="accent", size="sm")
        btn_apply.clicked.connect(self._apply_edited_theme)

        btn_save = TauButton("Сохранить JSON/YAML", left, size="sm")
        btn_save.clicked.connect(self._save_theme_file)

        btn_pkg = TauButton("Экспорт .tautheme (со шрифтами)", left, variant="info", size="sm")
        btn_pkg.clicked.connect(self._export_theme_pkg)

        btn_load = TauButton("Загрузить", left, size="sm")
        btn_load.clicked.connect(self._load_theme_file)

        btn_row.addWidget(btn_apply)
        btn_row.addWidget(btn_save)
        btn_row.addWidget(btn_pkg)
        btn_row.addWidget(btn_load)
        fl.addRow(btn_row)

        self.wcag_report = QPlainTextEdit(left)
        self.wcag_report.setReadOnly(True)
        self.wcag_report.setMaximumHeight(110)
        fl.addRow("TauInspector.validator (WCAG):", self.wcag_report)

        lay.addWidget(left, 3)

        right = TauSurface(page)
        rl = QVBoxLayout(right)
        rl.setContentsMargins(16, 16, 16, 16)
        rl.setSpacing(10)
        rl.addWidget(TauLabel("Живой предпросмотр токенов", right, role="h3"))
        for var, title in (
            ("default", "Default Button"),
            ("accent", "Accent Button"),
            ("success", "Success Button"),
            ("warning", "Warning Button"),
            ("error", "Error Button"),
            ("info", "Info Pill"),
        ):
            rl.addWidget(TauButton(title, right, variant=var, shape="pill" if var == "info" else "rect"))
        rl.addStretch()
        lay.addWidget(right, 2)
        return page

    def _on_ds_or_mode_changed(self) -> None:
        ds_id = self.ds_combo.currentData() or "material3"
        mode = self.mode_combo.currentData() or "light"
        theme = create_default_theme(ds_id, mode)
        self.engine.apply_theme(theme)
        self._refresh_theme_controls()

    def _refresh_theme_controls(self) -> None:
        t = self.engine.current_theme
        ds = BUILTIN_DESIGN_SYSTEMS.get(t.design_system)
        self.ds_desc_lbl.setText(ds.description if ds else "")
        if ds and ds.guideline_url:
            self.ds_url_lbl.setText(f'<a href="{ds.guideline_url}">{ds.guideline_url}</a>')
        else:
            self.ds_url_lbl.setText("")
        if ds and ds.recommended_fonts:
            self.rec_fonts_lbl.setText(f"Рекомендуемые шрифты для {ds.name}: {', '.join(ds.recommended_fonts)}")
        self.accent_edit.setText(t.colors.accent)
        self.bg_edit.setText(t.colors.bg)
        self.surface_edit.setText(t.colors.surface)
        self.radius_spin.setValue(t.geometry.radius_md)
        self.custom_qss_edit.setPlainText(t.custom_qss)
        issues = TauInspector.validator.validate_theme(t)
        if not issues:
            self.wcag_report.setPlainText("OK — все проверки WCAG AA пройдены без замечаний.")
        else:
            self.wcag_report.setPlainText("\n".join(f"[{i.severity.upper()}] {i.message}" for i in issues))

    def _apply_edited_theme(self) -> None:
        t = self.engine.current_theme.model_copy(deep=True)
        t.colors.accent = self.accent_edit.text().strip() or t.colors.accent
        t.colors.bg = self.bg_edit.text().strip() or t.colors.bg
        t.colors.surface = self.surface_edit.text().strip() or t.colors.surface
        t.geometry.radius_md = self.radius_spin.value()
        t.custom_qss = self.custom_qss_edit.toPlainText()
        self.engine.apply_theme(t)
        self._refresh_theme_controls()

    def _save_theme_file(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, "Сохранить тему", f"{self.engine.current_theme.id}.json", "Theme (*.json *.yaml)")
        if path:
            self.engine.save_theme(path)
            QMessageBox.information(self, "Сохранено", f"Тема сохранена в:\n{path}")

    def _export_theme_pkg(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, "Экспорт пакета темы", f"{self.engine.current_theme.id}.tautheme", "Tau Theme Package (*.tautheme)")
        if path:
            self.engine.export_theme_package(path)
            QMessageBox.information(self, "Экспортировано", f"Пакет темы (JSON + QSS + шрифты) сохранён:\n{path}")

    def _load_theme_file(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Загрузить тему", "", "Theme (*.tautheme *.json *.yaml *.yml)")
        if path:
            t = self.engine.load_theme(path)
            self.engine.apply_theme(t)
            self._refresh_theme_controls()

    # --- Вкладка 4: Animation Lab (TauAnimator) ---
    def _build_animator_tab(self) -> QWidget:
        page = QWidget()
        lay = QHBoxLayout(page)
        lay.setContentsMargins(14, 14, 14, 14)
        lay.setSpacing(14)

        ctrl = TauSurface(page, elevation="elevated")
        fl = QFormLayout(ctrl)
        fl.setContentsMargins(16, 16, 16, 16)
        self.anim_dur_spin = QSpinBox(ctrl)
        self.anim_dur_spin.setRange(20, 2000)
        self.anim_dur_spin.setValue(260)
        self.anim_int_spin = QDoubleSpinBox(ctrl)
        self.anim_int_spin.setRange(0.2, 2.0)
        self.anim_int_spin.setSingleStep(0.1)
        self.anim_int_spin.setValue(1.0)
        self.anim_easing = QComboBox(ctrl)
        self.anim_easing.addItems(["OutCubic", "OutQuart", "OutBack", "InOutQuad", "Linear"])
        fl.addRow("Длительность (мс):", self.anim_dur_spin)
        fl.addRow("Интенсивность:", self.anim_int_spin)
        fl.addRow("Кривая (QEasingCurve):", self.anim_easing)

        btn_play = TauButton("Проиграть Fade In на карточке", ctrl, icon_name="fa5s.play", variant="accent")
        btn_play.clicked.connect(self._play_demo_animation)
        fl.addRow(btn_play)
        lay.addWidget(ctrl, 2)

        stage = TauSurface(page)
        sl = QVBoxLayout(stage)
        sl.setContentsMargins(24, 24, 24, 24)
        self.anim_target_card = TauSurface(stage, elevation="elevated")
        tl = QVBoxLayout(self.anim_target_card)
        tl.setContentsMargins(20, 20, 20, 20)
        tl.addWidget(TauLabel("Тестовый виджет TauAnimator", self.anim_target_card, role="h3"))
        tl.addWidget(TauLabel("Настройте длительность, кривую и интенсивность слева и нажмите «Проиграть».", self.anim_target_card, role="body2", muted=True))
        self.demo_animator = TauAnimator(self.anim_target_card)
        sl.addWidget(self.anim_target_card)
        sl.addStretch()
        lay.addWidget(stage, 3)
        return page

    def _play_demo_animation(self) -> None:
        self.demo_animator.preset = TauAnimationPreset(
            name="demo_fade",
            duration_ms=self.anim_dur_spin.value(),
            easing=self.anim_easing.currentText(),
            intensity=self.anim_int_spin.value(),
        )
        self.demo_animator.play_fade_in()

    # --- Вкладка 5: Sound Lab (TauCompositor) ---
    def _build_sound_tab(self) -> QWidget:
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(14, 14, 14, 14)

        card = TauSurface(page, elevation="elevated")
        fl = QFormLayout(card)
        fl.setContentsMargins(16, 16, 16, 16)
        self.freq_spin = QDoubleSpinBox(card)
        self.freq_spin.setRange(80.0, 4000.0)
        self.freq_spin.setValue(540.0)
        self.dur_spin = QDoubleSpinBox(card)
        self.dur_spin.setRange(0.02, 1.5)
        self.dur_spin.setSingleStep(0.02)
        self.dur_spin.setValue(0.08)
        self.wave_combo = QComboBox(card)
        self.wave_combo.addItems(["sine", "triangle", "square"])
        fl.addRow("Частота (Hz):", self.freq_spin)
        fl.addRow("Длительность (с):", self.dur_spin)
        fl.addRow("Форма волны:", self.wave_combo)

        row = QHBoxLayout()
        btn_play = TauButton("Прослушать звук", card, icon_name="fa5s.volume-up", variant="accent")
        btn_play.clicked.connect(
            lambda: TauSoundEngine.instance().play_tone(
                self.freq_spin.value(), self.dur_spin.value(), self.wave_combo.currentText()
            )
        )
        btn_wav = TauButton("Сохранить в WAV", card, icon_name="fa5s.save")
        btn_wav.clicked.connect(self._save_wav)
        row.addWidget(btn_play)
        row.addWidget(btn_wav)
        fl.addRow(row)

        lay.addWidget(card)
        lay.addStretch()
        return page

    def _save_wav(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, "Сохранить WAV", "tau_sound.wav", "WAV (*.wav)")
        if path:
            TauSoundEngine.save_wav(
                path,
                freq_hz=self.freq_spin.value(),
                duration_s=self.dur_spin.value(),
                waveform=self.wave_combo.currentText(),
            )
            QMessageBox.information(self, "Готово", f"WAV сохранён:\n{path}")

    # --- Вкладка 6: Combinator & TauDataMediator Sandbox ---
    def _build_combinator_tab(self) -> QWidget:
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(14, 14, 14, 14)
        lay.setSpacing(12)

        # Демо 1: TauButtonPanel
        lay.addWidget(TauLabel("TauButtonPanel — оркестрация сворачивания со звуком", page, role="h3"))
        self.demo_panel = TauButtonPanel(parent=page)
        self.combinator_log = QPlainTextEdit(page)
        self.combinator_log.setReadOnly(True)
        self.combinator_log.setMaximumHeight(110)
        self.demo_panel.action_triggered.connect(lambda a: self.combinator_log.appendPlainText(f"[Action] {a}"))
        self.demo_panel.expanded_changed.connect(
            lambda exp: self.combinator_log.appendPlainText(f"[Orchestrator] expanded={exp}")
        )
        lay.addWidget(self.demo_panel)
        lay.addWidget(self.combinator_log)

        # Демо 2: TauDataMediator + реактивные TauBadge
        lay.addWidget(TauDivider(page))
        lay.addWidget(TauLabel("TauDataMediator + реактивные TauBadge (прототип для TauTabsWithBadges)", page, role="h3"))
        self._demo_records = [
            {"priority": "urgent"},
            {"priority": "urgent"},
            {"priority": "normal"},
        ]
        self._demo_mediator = TauDataMediator(list(self._demo_records), parent=self)
        self._demo_mediator.bind_badge(
            TauBadgeBinding("urgent", lambda rows: sum(1 for r in rows if r["priority"] == "urgent"), variant="error")
        )
        self._demo_mediator.bind_badge(
            TauBadgeBinding("normal", lambda rows: sum(1 for r in rows if r["priority"] == "normal"), variant="warning")
        )
        self._demo_mediator.bind_badge(
            TauBadgeBinding("total", lambda rows: len(rows), variant="accent")
        )

        med_card = TauSurface(page, elevation="elevated")
        ml = QHBoxLayout(med_card)
        b_urg = TauBadge(0, med_card, variant="error", hide_zero=False)
        b_nrm = TauBadge(0, med_card, variant="warning", hide_zero=False)
        b_tot = TauBadge(0, med_card, variant="accent", hide_zero=False)
        b_urg.bind_to_mediator(self._demo_mediator, "urgent")
        b_nrm.bind_to_mediator(self._demo_mediator, "normal")
        b_tot.bind_to_mediator(self._demo_mediator, "total")

        btn_add_urg = TauButton("+ Экстренный", med_card, variant="error", size="sm")
        btn_add_nrm = TauButton("+ Неотложный", med_card, variant="warning", size="sm")
        btn_reset = TauButton("Сброс", med_card, size="sm")

        def _add_rec(prio: str) -> None:
            self._demo_records.append({"priority": prio})
            self._demo_mediator.set_source(list(self._demo_records))

        def _reset_recs() -> None:
            self._demo_records.clear()
            self._demo_mediator.set_source(list(self._demo_records))

        btn_add_urg.clicked.connect(lambda: _add_rec("urgent"))
        btn_add_nrm.clicked.connect(lambda: _add_rec("normal"))
        btn_reset.clicked.connect(_reset_recs)

        ml.addWidget(TauLabel("Экстренные:", med_card, role="body2"))
        ml.addWidget(b_urg)
        ml.addWidget(TauLabel("Неотложные:", med_card, role="body2"))
        ml.addWidget(b_nrm)
        ml.addWidget(TauLabel("Всего:", med_card, role="body2"))
        ml.addWidget(b_tot)
        ml.addStretch()
        ml.addWidget(btn_add_urg)
        ml.addWidget(btn_add_nrm)
        ml.addWidget(btn_reset)
        lay.addWidget(med_card)
        lay.addStretch()
        return page

    # --- Вкладка 7: Генератор компонентов (TauInspector.generator) ---
    def _build_generator_tab(self) -> QWidget:
        page = QWidget()
        lay = QHBoxLayout(page)
        lay.setContentsMargins(12, 12, 12, 12)
        lay.setSpacing(12)

        left = TauSurface(page, elevation="elevated")
        fl = QFormLayout(left)
        fl.setContentsMargins(14, 14, 14, 14)

        self.gen_name = QLineEdit("TauCustomWidget", left)
        self.gen_kind = QComboBox(left)
        self.gen_kind.addItems(["atom", "combinator", "window", "dialog"])
        self.gen_base = QComboBox(left)
        self.gen_base.addItems(["QPushButton", "QLineEdit", "QSlider", "QFrame", "QWidget", "QDialog", "QTabWidget"])
        self.gen_variant = QComboBox(left)
        self.gen_variant.addItems(["default", "accent", "success", "warning", "error", "info"])
        self.gen_shape = QComboBox(left)
        self.gen_shape.addItems(["rect", "pill", "square", "round"])
        self.gen_signals = QLineEdit("state_changed:bool", left)

        self.chk_dec = QCheckBox("TauDecorator", left); self.chk_dec.setChecked(True)
        self.chk_ani = QCheckBox("TauAnimator", left); self.chk_ani.setChecked(True)
        self.chk_cmp = QCheckBox("TauCompositor", left); self.chk_cmp.setChecked(True)
        self.chk_orc = QCheckBox("TauOrchestrator", left); self.chk_orc.setChecked(True)
        self.chk_med = QCheckBox("TauDataMediator", left)

        fl.addRow("Имя класса:", self.gen_name)
        fl.addRow("Тип:", self.gen_kind)
        fl.addRow("Базовый Qt:", self.gen_base)
        fl.addRow("Вариант цвета:", self.gen_variant)
        fl.addRow("Форма (shape):", self.gen_shape)
        fl.addRow("Сигналы (name:type,...):", self.gen_signals)
        fl.addRow("Слои:", self.chk_dec)
        fl.addRow("", self.chk_ani)
        fl.addRow("", self.chk_cmp)
        fl.addRow("", self.chk_orc)
        fl.addRow("", self.chk_med)

        btn_preview = TauButton("Сгенерировать предпросмотр", left, variant="accent", size="sm")
        btn_preview.clicked.connect(self._update_gen_preview)
        btn_export = TauButton("Сохранить в src/tau/widgets/generated/", left, size="sm")
        btn_export.clicked.connect(self._export_generated_component)
        fl.addRow(btn_preview)
        fl.addRow(btn_export)

        lay.addWidget(left, 2)

        self.gen_code_view = QPlainTextEdit(page)
        self.gen_code_view.setReadOnly(True)
        lay.addWidget(self.gen_code_view, 3)

        self._update_gen_preview()
        return page

    def _current_blueprint(self) -> TauComponentBlueprint:
        sigs = []
        raw_s = self.gen_signals.text().strip()
        if raw_s:
            for item in raw_s.split(","):
                item = item.strip()
                if not item:
                    continue
                if ":" in item:
                    n, t = item.split(":", 1)
                    sigs.append(TauSignalSpec(name=n.strip(), arg_types=[a.strip() for a in t.split(";") if a.strip()]))
                else:
                    sigs.append(TauSignalSpec(name=item))
        return TauComponentBlueprint(
            class_name=self.gen_name.text().strip() or "TauCustomWidget",
            kind=self.gen_kind.currentText(),
            base_qt_class=self.gen_base.currentText(),
            default_variant=self.gen_variant.currentText(),
            default_shape=self.gen_shape.currentText(),
            use_decorator=self.chk_dec.isChecked(),
            use_animator=self.chk_ani.isChecked(),
            use_compositor=self.chk_cmp.isChecked(),
            use_orchestrator=self.chk_orc.isChecked(),
            use_data_mediator=self.chk_med.isChecked(),
            signals=sigs,
        )

    def _update_gen_preview(self) -> None:
        code = TauInspector.generator.render_component_code(self._current_blueprint())
        self.gen_code_view.setPlainText(code)

    def _export_generated_component(self) -> None:
        target = Path(__file__).resolve().parents[1] / "widgets" / "generated"
        py_path, spec_path = TauInspector.generator.generate_files(self._current_blueprint(), target)
        QMessageBox.information(self, "Компонент создан", f"Созданы файлы:\n{py_path}\n{spec_path}")

    # --- Вкладка 8: X-Ray Инспектор ---
    def _build_xray_tab(self) -> QWidget:
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(12, 12, 12, 12)
        btn = TauButton("Обновить снимок дерева виджетов (Ctrl+Shift+I)", page, size="sm")
        btn.clicked.connect(self._refresh_xray)
        self.xray_view = QPlainTextEdit(page)
        self.xray_view.setReadOnly(True)
        lay.addWidget(btn)
        lay.addWidget(self.xray_view, 1)
        return page

    def _open_xray_tab(self) -> None:
        self.tabs.setCurrentIndex(7)
        self._refresh_xray()

    def _refresh_xray(self) -> None:
        lines = TauInspector.xray.tree_summary(self, max_depth=4)
        self.xray_view.setPlainText("\n".join(lines))


def main(argv: Optional[list[str]] = None) -> None:
    app = QApplication(argv or sys.argv)
    win = TauStudioWindow()
    win.show()
    sys.exit(app.exec())
