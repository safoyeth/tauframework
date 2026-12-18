# -*- coding: utf-8 -*-
"""Автотесты Шага 4: интерактивный TauWorkbench — создание, сохранение и hot-reload TauRoundButton."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtWidgets import QApplication

from tau.inspector.generator import TauComponentBlueprint, TauGenerator, TauSignalSpec
from tau.studio.app import TauStudioWindow
from tau.studio.workbench import TauWorkbench


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance() or QApplication([])
    yield app


def test_workbench_create_save_and_hot_reload_tau_round_button(qapp, tmp_path: Path):
    wb = TauWorkbench(library_dir=tmp_path)
    bp = TauComponentBlueprint(
        class_name="TauRoundButton",
        base_qt_class="QPushButton",
        text="",
        icon_name="fa5s.plus",
        active_icon_name="fa5s.check",
        icon_only=True,
        default_variant="accent",
        default_shape="round",
        width_px=48,
        height_px=48,
        border_radius=24,
        click_sound="click",
        click_effect="pulse",
        checkable=True,
        signals=[TauSignalSpec(name="activated_custom", arg_types=["bool"])],
    )
    wb.load_blueprint(bp)
    assert wb._stage_widget is not None
    assert wb._stage_widget.width() == 48
    assert wb._stage_widget.height() == 48

    py_path, spec_path = wb.save_current_component()
    assert py_path.exists()
    assert spec_path.exists()
    assert wb.lib_list.count() == 1

    # Горячий импорт сгенерированного класса TauRoundButton и его живое создание
    cls = TauGenerator.load_component_class(py_path, "TauRoundButton")
    inst = cls()
    assert inst.width() == 48
    assert inst.height() == 48
    assert inst.isCheckable() is True
    assert inst.property("tauShape") == "round"
    assert hasattr(inst, "activated_custom")


def test_studio_opens_on_workbench_tab(qapp):
    win = TauStudioWindow()
    assert win.tabs.currentIndex() == 0
    assert win.tabs.tabText(0).startswith("1. Workbench")
    win.close()
