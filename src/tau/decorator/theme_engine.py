# -*- coding: utf-8 -*-
"""TauThemeEngine — единый компилятор QSS/CSS, загрузка/экспорт .tautheme без фризов."""

from __future__ import annotations

import json
import zipfile
from pathlib import Path
from typing import Optional

import yaml
from PyQt6.QtCore import QObject, pyqtSignal
from PyQt6.QtWidgets import QApplication

from tau.foundation.tokens import TauThemeSpec, create_default_theme
from tau.foundation.typography import TauFontRegistry


class TauThemeEngine(QObject):
    """Централизованный движок тем Tau (один qApp.setStyleSheet вместо сотни вызовов)."""

    theme_changed = pyqtSignal(object)  # TauThemeSpec

    _instance: Optional["TauThemeEngine"] = None

    def __init__(self, initial_theme: Optional[TauThemeSpec] = None) -> None:
        super().__init__()
        self._theme: TauThemeSpec = initial_theme or create_default_theme("material3", "light")

    @classmethod
    def instance(cls) -> "TauThemeEngine":
        """Возвращает синглтон ``TauThemeEngine``, безопасно пересоздавая его при удалении C++-объекта."""
        from PyQt6 import sip
        if cls._instance is None or sip.isdeleted(cls._instance):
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
        QScrollArea, QScrollArea > QWidget > QWidget {{
            background-color: transparent;
            border: none;
        }}
        QTabWidget::pane {{
            border: {g.border_width}px solid {c.border};
            border-radius: {g.radius_md}px;
            background-color: {c.bg};
        }}
        QComboBox QAbstractItemView {{
            background-color: {c.surface};
            color: {c.text};
            border: {g.border_width}px solid {c.border};
            selection-background-color: {c.accent};
            selection-color: {c.accent_text};
        }}
        QCheckBox {{
            color: {c.text};
            spacing: 6px;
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
        QLabel[tauComponent="TauBadge"] {{
            background-color: {c.accent};
            color: {c.accent_text};
            border-radius: 9px;
            padding: 1px 7px;
            font-weight: 700;
            font-size: 8pt;
        }}
        QLabel[tauComponent="TauBadge"][tauVariant="error"] {{ background-color: {c.error}; color: #FFFFFF; }}
        QLabel[tauComponent="TauBadge"][tauVariant="warning"] {{ background-color: {c.warning}; color: #FFFFFF; }}
        QLabel[tauComponent="TauBadge"][tauVariant="success"] {{ background-color: {c.success}; color: #FFFFFF; }}
        QLabel[tauComponent="TauBadge"][tauVariant="info"] {{ background-color: {c.info}; color: #FFFFFF; }}
        QLabel[tauComponent="TauBadge"][tauShape="dot"] {{ padding: 0px; min-width: 10px; max-width: 10px; min-height: 10px; max-height: 10px; border-radius: 5px; }}
        QFrame[tauComponent="TauChip"] {{
            background-color: {c.surface_elevated};
            border: {g.border_width}px solid {c.border};
            border-radius: 13px;
            padding: 2px 8px;
        }}
        QFrame[tauComponent="TauChip"][tauSelected="true"] {{
            background-color: {c.accent};
            border-color: {c.accent};
        }}
        QPushButton[tauSize="sm"] {{ min-height: {g.control_height_sm - 4}px; padding: 2px 10px; font-size: 9pt; }}
        QPushButton[tauSize="lg"] {{ min-height: {g.control_height_lg - 4}px; padding: 6px 20px; font-size: 11pt; }}
        QPushButton[tauShape="round"] {{ border-radius: {g.control_height_md // 2}px; padding: 0px; }}
        QFrame[tauComponent="TauTextFieldBox"] {{
            background-color: {c.surface};
            border: {g.border_width}px solid {c.border};
            border-radius: {g.radius_sm}px;
        }}
        QFrame[tauComponent="TauTextFieldBox"][tauFocused="true"] {{
            border: 2px solid {c.accent};
        }}
        QFrame[tauComponent="TauTextFieldBox"][tauState="error"] {{
            border: 2px solid {c.error};
        }}
        QFrame[tauComponent="TauTextFieldBox"][tauState="success"] {{
            border: 2px solid {c.success};
        }}
        QFrame[tauComponent="TauTextFieldBox"][tauFieldVariant="filled"] {{
            background-color: {c.surface_elevated};
            border: none;
            border-bottom: 2px solid {c.border};
            border-bottom-left-radius: 0px;
            border-bottom-right-radius: 0px;
        }}
        QFrame[tauComponent="TauTextFieldBox"][tauFieldVariant="filled"][tauFocused="true"] {{
            border-bottom: 2px solid {c.accent};
        }}
        QFrame[tauComponent="TauTextFieldBox"][tauFieldVariant="standard"] {{
            background-color: transparent;
            border: none;
            border-bottom: 2px solid {c.border};
            border-radius: 0px;
        }}
        QFrame[tauComponent="TauTextFieldBox"][tauFieldVariant="standard"][tauFocused="true"] {{
            border-bottom: 2px solid {c.accent};
        }}
        QLineEdit[tauInnerInput="true"] {{
            background-color: transparent;
            border: none;
            padding: 2px 4px;
            color: {c.text};
        }}
        QLineEdit[tauInnerInput="true"]:focus {{
            border: none;
        }}
        QLabel[tauHelperState="error"] {{ color: {c.error}; }}
        QLabel[tauHelperState="success"] {{ color: {c.success}; }}
        """

        # Отличительные правила конкретной дизайн-системы (без смешивания парадигм)
        ds_qss = ""
        if t.design_system == "material3":
            ds_qss = f"""
            QPushButton {{ border-radius: {g.control_height_md // 2}px; padding: 5px 18px; }}
            QPushButton[tauShape="square"] {{ border-radius: {g.radius_sm}px; }}
            QLineEdit {{ border-radius: {g.radius_sm}px; padding: 7px 12px; }}
            """
        elif t.design_system == "glass":
            grad_end = "#1B2A4A" if t.mode == "dark" else "#C3D9FA"
            ds_qss = f"""
            QMainWindow, QDialog {{
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 {c.bg}, stop:1 {grad_end});
            }}
            QFrame[tauSurface="true"] {{
                border: 1px solid {c.border};
                border-radius: {g.radius_md}px;
            }}
            QPushButton {{
                background-color: {c.surface};
                border: 1px solid {c.border};
                border-radius: {g.radius_sm}px;
            }}
            """
        elif t.design_system == "fluent2":
            ds_qss = f"""
            QLineEdit, QComboBox {{
                border-bottom: 2px solid {c.border};
                border-radius: {g.radius_sm}px;
            }}
            QLineEdit:focus, QComboBox:focus {{
                border: 1px solid {c.border};
                border-bottom: 2px solid {c.accent};
            }}
            """
        elif t.design_system == "cupertino":
            ds_qss = f"""
            QTabBar::tab {{
                border-radius: {g.radius_sm}px;
                margin: 2px 4px;
                padding: 5px 12px;
                border: none;
            }}
            QTabBar::tab:selected {{
                background-color: {c.accent};
                color: {c.accent_text};
                border-bottom: none;
            }}
            """
        elif t.design_system == "enterprise":
            ds_qss = f"""
            QPushButton {{ padding: 2px 10px; font-weight: 500; }}
            QLineEdit, QComboBox {{ padding: 3px 8px; }}
            QTabBar::tab {{ padding: 4px 10px; }}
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
        if ds_qss:
            parts.append(ds_qss)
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
        """Загружает спецификацию темы из JSON, YAML или пакета ``.tautheme`` (ZIP).

        Если передан архив ``.tautheme``, встроенные шрифты автоматически извлекаются
        и регистрируются в ``TauFontRegistry``.
        """
        p = Path(path)
        if p.suffix.lower() == ".tautheme" or zipfile.is_zipfile(p):
            return self.import_theme_package(p)
        raw = p.read_text(encoding="utf-8")
        data = yaml.safe_load(raw) if p.suffix.lower() in (".yml", ".yaml") else json.loads(raw)
        return TauThemeSpec.model_validate(data)

    def export_theme_package(
        self,
        path: Path | str,
        theme: Optional[TauThemeSpec] = None,
        include_registered_fonts: bool = True,
    ) -> Path:
        """Экспортирует тему в переносимый архив ``.tautheme`` вместе со шрифтами, QSS и CSS.

        Args:
            path: Целевой путь (обычно с расширением ``.tautheme``).
            theme: Спецификация темы (по умолчанию активная).
            include_registered_fonts: Включать ли загруженные в ``TauFontRegistry`` файлы шрифтов.

        Returns:
            Путь к созданному архиву ``.tautheme``.
        """
        p = Path(path)
        t = theme or self._theme
        p.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(p, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("theme.json", json.dumps(t.model_dump(mode="json"), ensure_ascii=False, indent=2))
            zf.writestr("compiled.qss", self.compile_qss(t))
            if t.custom_qss.strip():
                zf.writestr("custom.qss", t.custom_qss)
            if t.custom_css.strip():
                zf.writestr("custom.css", t.custom_css)
            if include_registered_fonts:
                for font_file in TauFontRegistry.instance().loaded_custom_fonts():
                    fp = Path(font_file)
                    if fp.exists():
                        zf.write(fp, arcname=f"fonts/{fp.name}")
        return p

    def import_theme_package(self, path: Path | str, fonts_extract_dir: Optional[Path | str] = None) -> TauThemeSpec:
        """Импортирует пакет ``.tautheme`` и регистрирует содержащиеся в нём шрифты.

        Args:
            path: Путь к архиву ``.tautheme``.
            fonts_extract_dir: Директория для распаковки шрифтов (по умолчанию ``~/.cache/tau/fonts``).

        Returns:
            Загруженная спецификация ``TauThemeSpec``.
        """
        p = Path(path)
        out_fonts = Path(fonts_extract_dir) if fonts_extract_dir else (Path.home() / ".cache" / "tau" / "fonts")
        with zipfile.ZipFile(p, "r") as zf:
            data = json.loads(zf.read("theme.json").decode("utf-8"))
            for member in zf.namelist():
                if member.startswith("fonts/") and not member.endswith("/"):
                    out_fonts.mkdir(parents=True, exist_ok=True)
                    dest = out_fonts / Path(member).name
                    dest.write_bytes(zf.read(member))
                    TauFontRegistry.instance().register_font_file(dest)
        return TauThemeSpec.model_validate(data)
