# -*- coding: utf-8 -*-
"""Tau Studio (Шаг 1 — Уровень 0): Типографика, Дизайн-системы/Темы, Звуки, Генератор и X-Ray."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Optional

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QKeySequence, QShortcut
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

from tau.compositor.sound_engine import TauSoundEngine
from tau.decorator.decorator import TauDecorator
from tau.decorator.theme_engine import TauThemeEngine
from tau.foundation.icons import TauIconEngine
from tau.foundation.tokens import BUILTIN_DESIGN_SYSTEMS, create_default_theme
from tau.foundation.typography import TauFontRegistry
from tau.inspector.inspector import TauComponentBlueprint, TauInspector, TauSignalSpec
from tau.widgets.foundation import TauDivider, TauLabel, TauSurface


class TauStudioWindow(QMainWindow):
    """Главное окно Tau Studio (собрано на компонентах самого tau-framework)."""

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Tau Studio — Песочница и генератор tau-framework (Уровень 0)")
        self.resize(1180, 780)
        self.engine = TauThemeEngine.instance()

        central = QWidget(self)
        root = QVBoxLayout(central)
        root.setContentsMargins(14, 12, 14, 12)
        root.setSpacing(10)

        # Верхняя панель (быстрое переключение дизайн-системы и темы)
        header = TauSurface(central, elevation="elevated")
        hl = QHBoxLayout(header)
        hl.setContentsMargins(14, 10, 14, 10)
        title = TauLabel("Tau Studio", header, role="h2")
        subtitle = TauLabel("7 слоёв · Уровень 0 (Фундамент)", header, role="caption", muted=True)
        title_box = QVBoxLayout()
        title_box.setSpacing(2)
        title_box.addWidget(title)
        title_box.addWidget(subtitle)
        hl.addLayout(title_box)
        hl.addStretch()

        self.ds_combo = QComboBox(header)
        for ds_id, ds in BUILTIN_DESIGN_SYSTEMS.items():
            self.ds_combo.addItem(ds.name, ds_id)
        self.ds_combo.currentIndexChanged.connect(self._on_ds_or_mode_changed)

        self.mode_combo = QComboBox(header)
        self.mode_combo.addItem("Светлая", "light")
        self.mode_combo.addItem("Тёмная", "dark")
        self.mode_combo.currentIndexChanged.connect(self._on_ds_or_mode_changed)

        hl.addWidget(TauLabel("Дизайн-система:", header, role="body2", muted=True))
        hl.addWidget(self.ds_combo)
        hl.addWidget(self.mode_combo)
        root.addWidget(header)

        # Вкладки студии
        self.tabs = QTabWidget(central)
        self.tabs.addTab(self._build_typography_tab(), "1. Типографика и шрифты")
        self.tabs.addTab(self._build_theme_tab(), "2. Конструктор тем & QSS")
        self.tabs.addTab(self._build_sound_tab(), "3. Sound Lab (Compositor)")
        self.tabs.addTab(self._build_generator_tab(), "4. Генератор (New → Atom)")
        self.tabs.addTab(self._build_xray_tab(), "5. X-Ray Инспектор")
        root.addWidget(self.tabs, 1)

        self.setCentralWidget(central)

        # Хоткей Ctrl+Shift+I открывает X-Ray инспектор
        sc = QShortcut(QKeySequence("Ctrl+Shift+I"), self)
        sc.activated.connect(self._open_xray_tab)

        self.engine.apply_theme(self.engine.current_theme)
        self._refresh_theme_controls()
        self._refresh_xray()

    # --- Вкладка 1: Типографика и шрифты ---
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

        btn_load_font = QPushButton("Загрузить шрифт (.ttf / .otf)", ctrl)
        btn_load_font.setIcon(TauIconEngine.instance().icon("fa5s.font", self.engine.current_theme.colors.accent))
        btn_load_font.clicked.connect(self._on_load_font_file)

        self.sample_input = QLineEdit("Съешь же ещё этих мягких французских булок, да выпей чаю — 0123456789", ctrl)
        self.sample_input.textChanged.connect(self._update_typography_samples)

        cl.addWidget(TauLabel("Шрифт:", ctrl, role="body2", muted=True))
        cl.addWidget(self.font_combo, 1)
        cl.addWidget(btn_load_font)
        lay.addWidget(ctrl)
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

    # --- Вкладка 2: Конструктор тем & Custom QSS ---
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
        fl.addRow("Гайдлайн:", self.ds_desc_lbl)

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
        self.custom_qss_edit.setMaximumHeight(160)
        fl.addRow("Custom QSS:", self.custom_qss_edit)

        btn_row = QHBoxLayout()
        btn_apply = QPushButton("Применить тему", left)
        TauDecorator.decorate(btn_apply, variant="accent")
        btn_apply.clicked.connect(self._apply_edited_theme)

        btn_save = QPushButton("Сохранить JSON/YAML", left)
        btn_save.clicked.connect(self._save_theme_file)

        btn_load = QPushButton("Загрузить тему", left)
        btn_load.clicked.connect(self._load_theme_file)

        btn_row.addWidget(btn_apply)
        btn_row.addWidget(btn_save)
        btn_row.addWidget(btn_load)
        fl.addRow(btn_row)

        self.wcag_report = QPlainTextEdit(left)
        self.wcag_report.setReadOnly(True)
        self.wcag_report.setMaximumHeight(120)
        fl.addRow("TauInspector.validator (WCAG):", self.wcag_report)

        lay.addWidget(left, 3)

        # Живая витрина вариантов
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
            ("info", "Info Button"),
        ):
            b = QPushButton(title, right)
            TauDecorator.decorate(b, variant=var, shape="pill" if var == "info" else None)
            rl.addWidget(b)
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

    def _load_theme_file(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Загрузить тему", "", "Theme (*.json *.yaml *.yml)")
        if path:
            t = self.engine.load_theme(path)
            self.engine.apply_theme(t)
            self._refresh_theme_controls()

    # --- Вкладка 3: Sound Lab ---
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
        btn_play = QPushButton("Прослушать звук", card)
        TauDecorator.decorate(btn_play, variant="accent")
        btn_play.clicked.connect(
            lambda: TauSoundEngine.instance().play_tone(
                self.freq_spin.value(), self.dur_spin.value(), self.wave_combo.currentText()
            )
        )
        btn_wav = QPushButton("Сохранить в WAV", card)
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

    # --- Вкладка 4: Генератор компонентов (TauInspector.generator) ---
    def _build_generator_tab(self) -> QWidget:
        page = QWidget()
        lay = QHBoxLayout(page)
        lay.setContentsMargins(12, 12, 12, 12)
        lay.setSpacing(12)

        left = TauSurface(page, elevation="elevated")
        fl = QFormLayout(left)
        fl.setContentsMargins(14, 14, 14, 14)

        self.gen_name = QLineEdit("TauButton", left)
        self.gen_kind = QComboBox(left)
        self.gen_kind.addItems(["atom", "combinator", "window", "dialog"])
        self.gen_base = QComboBox(left)
        self.gen_base.addItems(["QPushButton", "QLineEdit", "QSlider", "QFrame", "QWidget", "QDialog", "QTabWidget"])
        self.gen_signals = QLineEdit("state_changed:bool", left)

        self.chk_dec = QCheckBox("TauDecorator", left); self.chk_dec.setChecked(True)
        self.chk_ani = QCheckBox("TauAnimator", left); self.chk_ani.setChecked(True)
        self.chk_cmp = QCheckBox("TauCompositor", left); self.chk_cmp.setChecked(True)
        self.chk_orc = QCheckBox("TauOrchestrator", left); self.chk_orc.setChecked(True)
        self.chk_med = QCheckBox("TauDataMediator", left)

        fl.addRow("Имя класса:", self.gen_name)
        fl.addRow("Тип:", self.gen_kind)
        fl.addRow("Базовый Qt:", self.gen_base)
        fl.addRow("Сигналы (name:type,...):", self.gen_signals)
        fl.addRow("Слои:", self.chk_dec)
        fl.addRow("", self.chk_ani)
        fl.addRow("", self.chk_cmp)
        fl.addRow("", self.chk_orc)
        fl.addRow("", self.chk_med)

        btn_preview = QPushButton("Сгенерировать предпросмотр", left)
        TauDecorator.decorate(btn_preview, variant="accent")
        btn_preview.clicked.connect(self._update_gen_preview)
        btn_export = QPushButton("Сохранить в src/tau/widgets/", left)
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

    # --- Вкладка 5: X-Ray Инспектор ---
    def _build_xray_tab(self) -> QWidget:
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(12, 12, 12, 12)
        btn = QPushButton("Обновить снимок дерева виджетов (Ctrl+Shift+I)", page)
        btn.clicked.connect(self._refresh_xray)
        self.xray_view = QPlainTextEdit(page)
        self.xray_view.setReadOnly(True)
        lay.addWidget(btn)
        lay.addWidget(self.xray_view, 1)
        return page

    def _open_xray_tab(self) -> None:
        self.tabs.setCurrentIndex(4)
        self._refresh_xray()

    def _refresh_xray(self) -> None:
        lines = TauInspector.xray.tree_summary(self, max_depth=4)
        self.xray_view.setPlainText("\n".join(lines))


def main(argv: Optional[list[str]] = None) -> None:
    app = QApplication(argv or sys.argv)
    win = TauStudioWindow()
    win.show()
    sys.exit(app.exec())
