# -*- coding: utf-8 -*-
"""Автотесты Шага 1: 7 слоёв Tau, Уровень 0 (фундамент) и запуск Tau Studio."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtWidgets import QApplication

from tau import (
    BUILTIN_DESIGN_SYSTEMS,
    TauBadgeBinding,
    TauCombinator,
    TauDataMediator,
    TauDecorator,
    TauFontRegistry,
    TauInspector,
    TauSoundEngine,
    TauThemeEngine,
    TauTypographyScale,
    create_default_theme,
)
from tau.inspector.generator import TauComponentBlueprint, TauSignalSpec
from tau.inspector.validator import contrast_ratio
from tau.studio.app import TauStudioWindow
from tau.widgets.foundation import TauDivider, TauLabel, TauSurface


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance() or QApplication([])
    yield app


def test_design_systems_and_theme_compilation(qapp, tmp_path: Path):
    assert set(BUILTIN_DESIGN_SYSTEMS.keys()) >= {"material3", "glass", "fluent2", "cupertino", "enterprise"}
    engine = TauThemeEngine.instance()
    for ds_id in BUILTIN_DESIGN_SYSTEMS:
        for mode in ("light", "dark"):
            theme = create_default_theme(ds_id, mode)
            qss = engine.compile_qss(theme)
            assert "QPushButton" in qss
            assert theme.colors.accent in qss

    saved = engine.save_theme(tmp_path / "custom.yaml", create_default_theme("material3", "dark"))
    loaded = engine.load_theme(saved)
    assert loaded.id == "material3-dark"
    assert loaded.mode == "dark"


def test_typography_scale_and_registry(qapp):
    scale = TauTypographyScale()
    assert "display" in scale.roles
    assert "mono" in scale.roles
    f = scale.qfont("h1")
    assert f.pointSize() == scale.roles["h1"].size_pt
    assert isinstance(TauFontRegistry.instance().available_families(), list)


def test_data_mediator_and_badges(qapp):
    rows = [
        {"id": 1, "priority": "urgent", "status": "open"},
        {"id": 2, "priority": "urgent", "status": "done"},
        {"id": 3, "priority": "normal", "status": "open"},
    ]
    mediator = TauDataMediator(rows)
    seen = []
    mediator.badges_updated.connect(lambda d: seen.append(d))
    mediator.bind_badge(
        TauBadgeBinding(
            badge_id="urgent",
            evaluator=lambda data: sum(1 for r in data if r["priority"] == "urgent"),
            variant="error",
        )
    )
    assert mediator.badge_values["urgent"] == 2
    assert len(mediator.to_records()) == 3
    mediator.set_source(rows[:1])
    assert mediator.badge_values["urgent"] == 1
    assert seen[-1]["urgent"] == 1


def test_sound_engine_wav_export(tmp_path: Path):
    wav_path = TauSoundEngine.save_wav(tmp_path / "click.wav", freq_hz=520.0, duration_s=0.05)
    assert wav_path.exists()
    assert wav_path.stat().st_size > 100


def test_inspector_validator_generator_and_xray(qapp, tmp_path: Path):
    ratio = contrast_ratio("#000000", "#FFFFFF")
    assert ratio == 21.0
    issues = TauInspector.validator.validate_theme(create_default_theme("material3", "light"))
    assert all(i.severity != "error" for i in issues)

    bp = TauComponentBlueprint(
        class_name="TauSampleChip",
        kind="atom",
        base_qt_class="QPushButton",
        use_decorator=True,
        use_animator=True,
        use_compositor=True,
        use_orchestrator=True,
        signals=[TauSignalSpec(name="removed", arg_types=["str"])],
    )
    py_path, spec_path = TauInspector.generator.generate_files(bp, tmp_path)
    code = py_path.read_text(encoding="utf-8")
    assert "class TauSampleChip(" in code
    assert "removed = pyqtSignal(str)" in code
    assert spec_path.exists()

    surf = TauSurface()
    lbl = TauLabel("Hello", surf, role="h2")
    TauDivider(surf)
    TauDecorator.decorate(lbl, variant="accent")
    snap = TauInspector.xray.snapshot(lbl)
    assert snap["tau_properties"]["tauVariant"] == "accent"


def test_tau_studio_boots_headless(qapp):
    win = TauStudioWindow()
    assert win.tabs.count() == 5
    win.close()
