# -*- coding: utf-8 -*-
"""TauThemeEngine — единый компилятор QSS/CSS, загрузка/экспорт .tautheme без фризов."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

import yaml
from PyQt6.QtCore import QObject, pyqtSignal
from PyQt6.QtWidgets import QApplication

from tau.foundation.tokens import TauThemeSpec, create_default_theme


class TauThemeEngine(QObject):
    """Централизованный движок тем Tau (один qApp.setStyleSheet вместо сотни вызовов)."""

    theme_changed = pyqtSignal(object)  # TauThemeSpec

    _instance: Optional["TauThemeEngine"] = None

    def __init__(self, initial_theme: Optional[TauThemeSpec] = None) -> None:
        super().__init__()
        self._theme: TauThemeSpec = initial_theme or create_default_theme("material3", "light")

    @classmethod
    def instance(cls) -> "TauThemeEngine":
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    @property
    def current_theme(self) -> TauThemeSpec:
        return self._theme

    def compile_qss(self, theme: Optional[TauThemeSpec] = None) -> str:
        """Компилирует полную таблицу стилей QSS из токенов темы, переопределений и ``custom_qss``.

        Args:
            theme: Спецификация темы. Если не передана, используется активная тема движка.

        Returns:
            Готовая строка QSS для применения к ``QApplication``.
        """
        t = theme or self._theme
        c = t.colors
        g = t.geometry
        fam = t.typography.resolve_family()
        mono = t.typography.resolve_mono_family()
        body_pt = t.typography.roles["body1"].size_pt

        base_qss = f"""
        QWidget {{
            font-family: "{fam}";
            font-size: {body_pt}pt;
            color: {c.text};
        }}
        QMainWindow, QDialog {{
            background-color: {c.bg};
            color: {c.text};
        }}
        QFrame[tauSurface="true"] {{
            background-color: {c.surface};
            border: {g.border_width}px solid {c.border};
            border-radius: {g.radius_md}px;
        }}
        QFrame[tauSurface="true"][tauElevation="elevated"] {{
            background-color: {c.surface_elevated};
        }}
        QFrame[tauDivider="true"] {{
            background-color: {c.border};
            border: none;
        }}
        QLabel[tauRole="muted"] {{
            color: {c.text_muted};
        }}
        QLabel[tauMono="true"] {{
            font-family: "{mono}";
        }}
        QPushButton {{
            background-color: {c.surface};
            color: {c.text};
            border: {g.border_width}px solid {c.border};
            border-radius: {g.radius_sm}px;
            min-height: {g.control_height_md - 4}px;
            padding: 4px 14px;
            font-weight: 600;
        }}
        QPushButton:hover {{
            background-color: {c.surface_hover};
        }}
        QPushButton[tauVariant="accent"], QPushButton[tauVariant="primary"] {{
            background-color: {c.accent};
            color: {c.accent_text};
            border-color: {c.accent};
        }}
        QPushButton[tauVariant="accent"]:hover, QPushButton[tauVariant="primary"]:hover {{
            background-color: {c.accent_hover};
        }}
        QPushButton[tauVariant="success"] {{
            background-color: {c.success};
            color: #FFFFFF;
            border-color: {c.success};
        }}
        QPushButton[tauVariant="warning"] {{
            background-color: {c.warning};
            color: #FFFFFF;
            border-color: {c.warning};
        }}
        QPushButton[tauVariant="error"] {{
            background-color: {c.error};
            color: #FFFFFF;
            border-color: {c.error};
        }}
        QPushButton[tauVariant="info"] {{
            background-color: {c.info};
            color: #FFFFFF;
            border-color: {c.info};
        }}
        QPushButton[tauShape="pill"] {{
            border-radius: {g.control_height_md // 2}px;
        }}
        QPushButton[tauShape="square"] {{
            border-radius: {g.radius_xs}px;
        }}
        QLineEdit, QPlainTextEdit, QTextEdit, QComboBox, QSpinBox, QDoubleSpinBox {{
            background-color: {c.surface};
            color: {c.text};
            border: {g.border_width}px solid {c.border};
            border-radius: {g.radius_sm}px;
            padding: 5px 10px;
        }}
        QLineEdit:focus, QPlainTextEdit:focus, QTextEdit:focus, QComboBox:focus {{
            border: 2px solid {c.accent};
        }}
        QTabWidget::pane {{
            border: {g.border_width}px solid {c.border};
            border-radius: {g.radius_md}px;
            background-color: {c.surface};
        }}
        QTabBar::tab {{
            background-color: {c.surface_elevated};
            color: {c.text_muted};
            padding: 7px 14px;
            margin-right: 4px;
            border-top-left-radius: {g.radius_sm}px;
            border-top-right-radius: {g.radius_sm}px;
        }}
        QTabBar::tab:selected {{
            background-color: {c.surface};
            color: {c.accent};
            font-weight: 600;
            border-bottom: 2px solid {c.accent};
        }}
        """

        comp_rules = []
        for comp_name, ov in t.components.items():
            decls = []
            if ov.bg:
                decls.append(f"background-color: {ov.bg};")
            if ov.fg:
                decls.append(f"color: {ov.fg};")
            if ov.border:
                decls.append(f"border-color: {ov.border};")
            if ov.radius is not None:
                decls.append(f"border-radius: {ov.radius}px;")
            if ov.height is not None:
                decls.append(f"min-height: {ov.height}px;")
            if decls:
                comp_rules.append(f'[tauComponent="{comp_name}"] {{ ' + " ".join(decls) + " }")

        parts = [base_qss]
        if comp_rules:
            parts.append("\n".join(comp_rules))
        if t.custom_qss.strip():
            parts.append("/* === Custom QSS === */\n" + t.custom_qss)
        return "\n".join(parts)

    def apply_theme(self, theme: TauThemeSpec, app: Optional[QApplication] = None) -> str:
        """Применяет тему на уровне всего ``QApplication`` одним вызовом ``setStyleSheet``.

        После применения испускает сигнал ``theme_changed``.

        Args:
            theme: Новая спецификация темы.
            app: Экземпляр ``QApplication`` (по умолчанию ``QApplication.instance()``).

        Returns:
            Скомпилированный текст QSS.
        """
        self._theme = theme
        qss = self.compile_qss(theme)
        target_app = app or QApplication.instance()
        if isinstance(target_app, QApplication):
            target_app.setStyleSheet(qss)
        self.theme_changed.emit(theme)
        return qss

    def save_theme(self, path: Path | str, theme: Optional[TauThemeSpec] = None) -> Path:
        p = Path(path)
        t = theme or self._theme
        p.parent.mkdir(parents=True, exist_ok=True)
        data = t.model_dump(mode="json")
        if p.suffix.lower() in (".yml", ".yaml"):
            p.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False), encoding="utf-8")
        else:
            p.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        return p

    def load_theme(self, path: Path | str) -> TauThemeSpec:
        p = Path(path)
        raw = p.read_text(encoding="utf-8")
        data = yaml.safe_load(raw) if p.suffix.lower() in (".yml", ".yaml") else json.loads(raw)
        return TauThemeSpec.model_validate(data)
