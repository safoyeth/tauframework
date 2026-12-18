# -*- coding: utf-8 -*-
"""Автотесты Шага 3: поля ввода MUI (Уровень 2), TauTabsWithBadges, круглые кнопки и переключатель звука."""

from __future__ import annotations

import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtWidgets import QApplication, QLabel, QLineEdit

from tau import (
    TauBadgeBinding,
    TauButton,
    TauDataMediator,
    TauPasswordField,
    TauSearchField,
    TauSelectField,
    TauSoundEngine,
    TauTabsWithBadges,
    TauTextField,
)
from tau.studio.app import TauStudioWindow


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance() or QApplication([])
    yield app


def test_text_field_variants_and_regex_validation(qapp):
    tf = TauTextField("Email", field_variant="outlined", clearable=True)
    tf.set_validator_regex(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", "Неверный email")

    tf.setText("bad-email")
    assert not tf.validate()
    assert tf._state == "error"

    tf.setText("ok@example.com")
    assert tf.validate()
    assert tf._state == "success"

    tf.clear()
    assert tf.text() == ""


def test_search_password_and_select_fields(qapp):
    sf = TauSearchField()
    submitted = []
    sf.searchSubmitted.connect(submitted.append)
    sf.setText("12345")
    sf.returnPressed.emit()
    assert submitted == ["12345"]

    pf = TauPasswordField()
    assert pf.input.echoMode() == QLineEdit.EchoMode.Password
    pf.toggle_visibility()
    assert pf.input.echoMode() == QLineEdit.EchoMode.Normal

    sel = TauSelectField("Профиль", ["A", "B", "C"])
    assert sel.currentText() == "A"


def test_tabs_with_badges_and_mediator(qapp):
    rows = [{"p": "urgent"}, {"p": "urgent"}, {"p": "normal"}]
    med = TauDataMediator(rows)
    med.bind_badge(TauBadgeBinding("urgent", lambda d: sum(1 for r in d if r["p"] == "urgent"), variant="error"))
    med.bind_badge(TauBadgeBinding("normal", lambda d: sum(1 for r in d if r["p"] == "normal"), variant="warning"))

    tabs = TauTabsWithBadges(badge_layout="vertical")
    idx = tabs.add_tau_tab(QLabel("Body"), "Мониторинг", icon_name="fa5s.bell")
    tabs.attach_mediator_badges(idx, med, [("urgent", "error", "pill"), ("normal", "warning", "pill")], hide_zero=False)

    assert tabs.tab_badge(idx, "urgent").text() == "2"
    assert tabs.tab_badge(idx, "normal").text() == "1"

    med.set_source([{"p": "normal"}])
    assert tabs.tab_badge(idx, "urgent").text() == "0"
    assert tabs.tab_badge(idx, "normal").text() == "1"


def test_round_button_geometry_and_studio_sound_toggle(qapp):
    btn = TauButton("+", variant="accent", shape="round", sound="")
    assert btn.width() == btn.height()

    win = TauStudioWindow()
    win.sound_switch.setChecked(False, animate=False)
    assert TauSoundEngine.instance().enabled is False
    win.sound_switch.setChecked(True, animate=False)
    assert TauSoundEngine.instance().enabled is True
    win.close()
