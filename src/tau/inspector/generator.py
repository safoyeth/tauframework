# -*- coding: utf-8 -*-
"""TauInspector.generator — полная кодогенерация и горячая загрузка компонентов Tau (7 слоёв)."""

from __future__ import annotations

import importlib.util
import json
import re
from pathlib import Path
from typing import List, Optional, Tuple, Type

from pydantic import BaseModel, Field


class TauSignalSpec(BaseModel):
    """Описание пользовательского Qt-сигнала для генерации ``pyqtSignal(...)``."""

    name: str
    arg_types: List[str] = Field(default_factory=list)


class TauComponentBlueprint(BaseModel):
    """Полная декларативная спецификация компонента (``.taucomp.json``) по всем 7 слоям Tau."""

    # Общие метаданные
    class_name: str = "TauRoundButton"
    kind: str = "atom"  # atom | combinator | window | dialog
    base_qt_class: str = "QPushButton"
    category: str = "Inputs"
    description: str = ""

    # Слой 1: TauDecorator (внешний вид)
    text: str = ""
    icon_name: str = ""
    active_icon_name: str = ""
    icon_only: bool = False
    default_variant: str = "accent"
    default_shape: str = "round"  # rect | pill | square | round
    width_px: int = 0   # 0 = авто
    height_px: int = 0  # 0 = авто
    border_radius: int = -1  # -1 = из темы
    custom_bg: str = ""
    custom_fg: str = ""
    custom_border: str = ""
    custom_qss: str = ""
    use_decorator: bool = True

    # Слой 2: TauAnimator (анимации)
    use_animator: bool = True
    hover_effect: str = "none"   # none | fade | lift
    click_effect: str = "pulse"  # none | pulse | fade
    anim_duration_ms: int = 160
    anim_easing: str = "OutCubic"

    # Слой 3: TauCompositor (звуки)
    use_compositor: bool = True
    hover_sound: str = ""
    click_sound: str = "click"

    # Слой 4: TauOrchestrator (состояния, сигналы, слоты)
    use_orchestrator: bool = True
    checkable: bool = False
    signals: List[TauSignalSpec] = Field(default_factory=list)

    # Слой 6: TauDataMediator (данные)
    use_data_mediator: bool = False


def _to_snake_case(name: str) -> str:
    s1 = re.sub(r"(.)([A-Z][a-z]+)", r"\1_\2", name)
    return re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", s1).lower()


class TauGenerator:
    """Подсистема кодогенерации и загрузки библиотеки виджетов внутри ``TauInspector``."""

    @staticmethod
    def render_component_code(bp: TauComponentBlueprint) -> str:
        """Генерирует чистый, самодостаточный Python-модуль класса компонента по ``TauComponentBlueprint``.

        Args:
            bp: Спецификация компонента со всеми настройками слоёв.

        Returns:
            Исходный код Python-модуля.
        """
        imports = [
            "from __future__ import annotations",
            "from typing import Optional",
            "from PyQt6.QtCore import QSize, Qt, pyqtSignal",
            f"from PyQt6.QtWidgets import {bp.base_qt_class}, QWidget",
        ]
        bases: List[str] = []
        if bp.use_orchestrator:
            imports.append("from tau.orchestrator.orchestrator import TauOrchestrator")
            bases.append("TauOrchestrator")
        if bp.use_compositor:
            imports.append("from tau.compositor.sound_engine import TauCompositor")
            bases.append("TauCompositor")
        if bp.use_decorator:
            imports.append("from tau.decorator.decorator import TauDecorator")
            imports.append("from tau.decorator.theme_engine import TauThemeEngine")
        if bp.icon_name or bp.active_icon_name:
            imports.append("from tau.foundation.icons import TauIconEngine")
        if bp.use_animator:
            imports.append("from tau.animator.animator import TauAnimationPreset, TauAnimator")
        if bp.use_data_mediator:
            imports.append("from tau.data_mediator.mediator import TauDataMediator")
        bases.append(bp.base_qt_class)

        sig_lines = []
        for sig in bp.signals:
            args = ", ".join(sig.arg_types)
            sig_lines.append(f"    {sig.name} = pyqtSignal({args})")

        init_body: List[str] = ["        super().__init__(parent)"]
        if bp.base_qt_class in ("QPushButton", "QLabel", "QCheckBox") and bp.text and not bp.icon_only:
            init_body.append(f"        self.setText({bp.text!r})")
        elif bp.base_qt_class == "QLineEdit" and bp.text:
            init_body.append(f"        self.setPlaceholderText({bp.text!r})")

        if bp.base_qt_class == "QPushButton":
            init_body.append("        self.setCursor(Qt.CursorShape.PointingHandCursor)")
            if bp.checkable:
                init_body.append("        self.setCheckable(True)")

        if bp.width_px > 0 and bp.height_px > 0:
            init_body.append(f"        self.setFixedSize({bp.width_px}, {bp.height_px})")
        elif bp.width_px > 0:
            init_body.append(f"        self.setFixedWidth({bp.width_px})")
        elif bp.height_px > 0:
            init_body.append(f"        self.setFixedHeight({bp.height_px})")
        elif bp.default_shape == "round":
            init_body.append("        self.setFixedSize(44, 44)")

        if bp.use_decorator:
            init_body.append(
                f'        TauDecorator.decorate(self, component="{bp.class_name}", variant=variant, shape=shape)'
            )

        # Индивидуальные стилевые переопределения из Workbench
        style_parts: List[str] = []
        if bp.border_radius >= 0:
            style_parts.append(f"border-radius: {bp.border_radius}px;")
        elif bp.default_shape == "round":
            rad = (min(bp.width_px, bp.height_px) // 2) if (bp.width_px > 0 and bp.height_px > 0) else 22
            style_parts.append(f"border-radius: {rad}px;")
        if bp.custom_bg:
            style_parts.append(f"background-color: {bp.custom_bg};")
        if bp.custom_fg:
            style_parts.append(f"color: {bp.custom_fg};")
        if bp.custom_border:
            style_parts.append(f"border: 1px solid {bp.custom_border};")
        if bp.default_shape == "round":
            style_parts.append("padding: 0px;")
        if bp.custom_qss.strip():
            style_parts.append(bp.custom_qss.strip())
        if style_parts:
            qss_inline = " ".join(style_parts)
            init_body.append(f"        self.setStyleSheet({qss_inline!r})")

        if bp.icon_name and bp.base_qt_class == "QPushButton":
            init_body.append(f"        self._base_icon = {bp.icon_name!r}")
            init_body.append(f"        self._active_icon = {(bp.active_icon_name or bp.icon_name)!r}")
            init_body.append("        self._refresh_tau_icon()")
            init_body.append("        TauThemeEngine.instance().theme_changed.connect(self._refresh_tau_icon)")

        if bp.use_animator:
            init_body.append(
                f'        self.animator = TauAnimator(self, TauAnimationPreset(name="{bp.click_effect}", duration_ms={bp.anim_duration_ms}, easing="{bp.anim_easing}"))'
            )

        if bp.use_data_mediator:
            init_body.append("        self.mediator = TauDataMediator(parent=self)")

        if bp.base_qt_class == "QPushButton" and (bp.use_compositor or bp.use_animator or bp.checkable):
            init_body.append("        self.clicked.connect(self._on_tau_clicked)")

        extra_methods: List[str] = []
        if bp.icon_name and bp.base_qt_class == "QPushButton":
            extra_methods.extend(
                [
                    "    def _refresh_tau_icon(self, _theme=None) -> None:",
                    '        """Обновляет иконку в соответствии с активной темой и состоянием."""',
                    "        c = TauThemeEngine.instance().current_theme.colors",
                    "        is_act = self.isChecked() if self.isCheckable() else False",
                    "        ic_name = self._active_icon if is_act else self._base_icon",
                    "        color = c.accent_text if self.property('tauVariant') in ('accent', 'primary') else c.text",
                    "        self.setIcon(TauIconEngine.instance().icon(ic_name, color))",
                    "        self.setIconSize(QSize(18, 18))",
                    "",
                ]
            )

        if bp.base_qt_class == "QPushButton" and (bp.use_compositor or bp.use_animator or bp.checkable):
            click_lines = [
                "    def _on_tau_clicked(self) -> None:",
                '        """Обрабатывает клик: звук, анимация и обновление состояния."""',
            ]
            if bp.use_compositor and bp.click_sound:
                click_lines.append(f"        self.play_tau_sound({bp.click_sound!r})")
            if bp.use_animator and bp.click_effect != "none":
                click_lines.append("        self.animator.play_fade_in()")
            if bp.checkable and bp.icon_name:
                click_lines.append("        self._refresh_tau_icon()")
            if bp.use_orchestrator and bp.checkable:
                click_lines.append('        self.set_tau_state("checked", self.isChecked())')
            if len(click_lines) == 2:
                click_lines.append("        pass")
            click_lines.append("")
            extra_methods.extend(click_lines)

        doc = bp.description or f"Компонент {bp.class_name} (создан в Tau Studio на базе {bp.base_qt_class})."
        lines = [
            "# -*- coding: utf-8 -*-",
            f'"""{doc}"""',
            "",
            *imports,
            "",
            "",
            f"class {bp.class_name}({', '.join(bases)}):",
            f'    """{doc}"""',
            "",
            *(sig_lines + [""] if sig_lines else []),
            f'    def __init__(self, parent: Optional[QWidget] = None, variant: str = "{bp.default_variant}", shape: str = "{bp.default_shape}") -> None:',
            *init_body,
            "",
            *extra_methods,
        ]
        return "\n".join(lines)

    @classmethod
    def generate_files(cls, bp: TauComponentBlueprint, target_dir: Path | str) -> Tuple[Path, Path]:
        """Сохраняет Python-модуль компонента и его JSON-спецификацию в указанную директорию."""
        out_dir = Path(target_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        stem = _to_snake_case(bp.class_name)
        py_path = out_dir / f"{stem}.py"
        spec_path = out_dir / f"{stem}.taucomp.json"
        py_path.write_text(cls.render_component_code(bp), encoding="utf-8")
        spec_path.write_text(json.dumps(bp.model_dump(mode="json"), ensure_ascii=False, indent=2), encoding="utf-8")
        return py_path, spec_path

    @staticmethod
    def list_library(library_dir: Path | str) -> List[Tuple[TauComponentBlueprint, Path]]:
        """Возвращает все сохранённые компоненты из директории библиотеки ``.taucomp.json``."""
        d = Path(library_dir)
        if not d.is_dir():
            return []
        result: List[Tuple[TauComponentBlueprint, Path]] = []
        for spec_file in sorted(d.glob("*.taucomp.json")):
            try:
                bp = TauComponentBlueprint.model_validate(json.loads(spec_file.read_text(encoding="utf-8")))
                result.append((bp, spec_file))
            except Exception:
                continue
        return result

    @staticmethod
    def load_component_class(py_path: Path | str, class_name: str) -> Type:
        """Динамически загружает класс сгенерированного компонента из ``.py`` файла (hot-reload)."""
        p = Path(py_path)
        mod_name = f"tau_generated_{p.stem}"
        spec = importlib.util.spec_from_file_location(mod_name, str(p))
        if spec is None or spec.loader is None:
            raise ImportError(f"Не удалось загрузить модуль {p}")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return getattr(mod, class_name)
