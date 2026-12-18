# -*- coding: utf-8 -*-
"""Автотесты Шага 2: атомы Уровня 1, TauButtonPanel, пакеты .tautheme и расширенная Tau Studio."""

from __future__ import annotations

import os
import zipfile
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication

from tau import (
    BUILTIN_DESIGN_SYSTEMS,
    TauBadge,
    TauBadgeBinding,
    TauButton,
    TauButtonPanel,
    TauChip,
    TauDataMediator,
    TauIconButton,
    TauSlider,
    TauSwitch,
    TauThemeEngine,
    create_default_theme,
)
from tau.studio.app import TauStudioWindow


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance() or QApplication([])
    yield app


def test_design_systems_have_guidelines_and_distinct_accents(qapp):
    accents = set()
    for ds_id, ds in BUILTIN_DESIGN_SYSTEMS.items():
        assert ds.guideline_url.startswith("https://")
        assert len(ds.recommended_fonts) >= 1
        t = create_default_theme(ds_id, "light")
        accents.add(t.colors.accent)
    assert len(accents) == len(BUILTIN_DESIGN_SYSTEMS)


def test_tautheme_package_export_and_import(qapp, tmp_path: Path):
    engine = TauThemeEngine.instance()
    theme = create_default_theme("glass", "dark")
    theme.custom_qss = "QPushButton { letter-spacing: 1px; }"
    theme.custom_css = "body { font-family: Inter; }"
    pkg_path = tmp_path / "glass_dark.tautheme"

    engine.export_theme_package(pkg_path, theme)
    assert pkg_path.exists()
    with zipfile.ZipFile(pkg_path, "r") as zf:
        names = set(zf.namelist())
        assert {"theme.json", "compiled.qss", "custom.qss", "custom.css"} <= names

    loaded = engine.load_theme(pkg_path)
    assert loaded.design_system == "glass"
    assert loaded.custom_qss == theme.custom_qss
    assert loaded.custom_css == theme.custom_css


def test_level1_atoms_behavior(qapp):
    # TauBadge + TauDataMediator
    data = [{"prio": "urgent"}, {"prio": "normal"}]
    med = TauDataMediator(data)
    med.bind_badge(TauBadgeBinding("urgent", lambda rows: sum(1 for r in rows if r["prio"] == "urgent"), variant="error"))
    badge = TauBadge(0, variant="error", hide_zero=True)
    badge.bind_to_mediator(med, "urgent")
    assert badge.text() == "1"
    med.set_source([])
    assert badge.text() == "0"

    # TauChip
    chip = TauChip("Tag", selectable=True, removable=True, sound_enabled=False)
    assert not chip.is_selected()
    chip.set_selected(True)
    assert chip.is_selected()

    # TauButton icon_only
    btn = TauButton("Сохранить", icon_name="fa5s.save", variant="accent", sound="")
    assert btn.text() == "Сохранить"
    btn.set_icon_only(True)
    assert btn.text() == ""
    btn.set_icon_only(False)
    assert btn.text() == "Сохранить"

    # TauIconButton
    ib = TauIconButton("fa5s.star", active_icon_name="fa5s.heart", sound="")
    assert not ib.is_active()
    ib.set_active(True)
    assert ib.is_active()

    # TauSwitch & TauSlider
    sw = TauSwitch(checked=False, sound="")
    sw.setChecked(True, animate=False)
    assert sw.isChecked()
    sl = TauSlider(Qt.Orientation.Horizontal, minimum=0, maximum=100, value=75)
    assert sl.value() == 75


def test_button_panel_combinator(qapp):
    panel = TauButtonPanel()
    assert panel.is_expanded()
    panel.toggle_expanded()
    assert not panel.is_expanded()
    assert all(b.text() == "" for b in panel.buttons)
    panel.toggle_expanded()
    assert panel.is_expanded()
    assert panel.buttons[0].text() == "Сохранить"


def test_tau_studio_has_all_8_tabs(qapp):
    win = TauStudioWindow()
    assert win.tabs.count() == 8
    win.close()
