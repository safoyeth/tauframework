# -*- coding: utf-8 -*-
"""Автотесты Шага 5: метафреймворк — градиенты, QSS-состояния, анимации по триггерам, пикер иконок и сигналы/слоты/wiring."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtWidgets import QApplication, QPushButton

from tau.animator.animator import TauAnimationPreset, TauAnimator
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
from tau.studio.workbench import TauWorkbench, introspect_qt_signals


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance() or QApplication([])
    yield app


def test_gradient_and_state_qss_compilation():
    bp = TauComponentBlueprint(
        class_name="TauGradBtn",
        base_qt_class="QPushButton",
        default_shape="round",
        width_px=52,
        height_px=52,
        border_radius=26,
        gradient=TauGradientSpec(kind="linear", color_start="#3B82F6", color_end="#8B5CF6", angle_deg=135),
        state_qss=TauStateQssSpec(
            hover="border: 2px solid #FFFFFF;",
            pressed="background-color: #1D4ED8;",
            disabled="opacity: 0.5;",
        ),
    )
    qss = compile_blueprint_qss(bp)
    assert "qlineargradient(" in qss
    assert "QPushButton:hover { border: 2px solid #FFFFFF; }" in qss
    assert "QPushButton:pressed { background-color: #1D4ED8; }" in qss
    assert "QPushButton:disabled { opacity: 0.5; }" in qss

    rad_qss = TauGradientSpec(kind="radial", color_start="#10B981", color_end="#047857").to_qss()
    assert "qradialgradient(" in rad_qss


def test_animator_multi_trigger_presets(qapp):
    btn = QPushButton("Anim")
    anim = TauAnimator(
        btn,
        hover_preset=TauAnimationPreset(name="glow", duration_ms=100),
        click_preset=TauAnimationPreset(name="shake", duration_ms=100),
        show_preset=TauAnimationPreset(name="fade", duration_ms=100),
    )
    anim.play_preset(anim.hover_preset)
    anim.play_preset(anim.click_preset)
    anim.play_lift()
    assert anim.hover_preset.name == "glow"
    assert anim.click_preset.name == "shake"


def test_icon_picker_and_qt_standard_icon(qapp):
    btn = QPushButton()
    ic_qt = resolve_tau_icon(btn, "qt:SP_DialogOkButton", "#3B82F6")
    assert not ic_qt.isNull()
    dlg = TauIconPickerDialog("fa5s.plus")
    assert dlg.qta_list.count() > 20
    assert dlg.qt_list.count() > 10
    dlg.close()


def test_workbench_full_metaframework_roundtrip(qapp, tmp_path: Path):
    wb = TauWorkbench(library_dir=tmp_path)
    assert "clicked()" in introspect_qt_signals(QPushButton())

    bp = TauComponentBlueprint(
        class_name="TauGradientOrbButton",
        base_qt_class="QPushButton",
        icon_name="qt:SP_DialogOkButton",
        icon_only=True,
        default_variant="accent",
        default_shape="round",
        width_px=56,
        height_px=56,
        border_radius=28,
        gradient=TauGradientSpec(kind="radial", color_start="#3B82F6", color_end="#6366F1"),
        state_qss=TauStateQssSpec(hover="border: 2px solid #FFFFFF;"),
        hover_effect="glow",
        click_effect="shake",
        click_sound="success",
        checkable=True,
        signals=[TauSignalSpec(name="orb_toggled", arg_types=["bool"])],
        slots=[TauSlotSpec(name="on_orb_toggle", arg_types=["bool"], body="self.orb_toggled.emit(arg0)")],
        wiring=[TauWiringRule(source_signal="toggled", target_action="on_orb_toggle")],
    )
    wb.load_blueprint(bp)
    py_path, spec_path = wb.save_current_component()
    assert py_path.exists() and spec_path.exists()

    cls = TauGenerator.load_component_class(py_path, "TauGradientOrbButton")
    inst = cls()
    received = []
    inst.orb_toggled.connect(received.append)
    inst.setChecked(True)
    assert received == [True]
    assert inst.width() == 56 and inst.height() == 56
