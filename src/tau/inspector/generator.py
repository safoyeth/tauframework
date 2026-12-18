# -*- coding: utf-8 -*-
"""TauInspector.generator — метафреймворк кодогенерации: градиенты, QSS-состояния, анимации по триггерам, сигналы/слоты и комбинаторы."""

from __future__ import annotations

import importlib.util
import json
import math
import re
from pathlib import Path
from typing import List, Optional, Tuple, Type

from pydantic import BaseModel, Field


class TauSignalSpec(BaseModel):
    """Описание пользовательского Qt-сигнала ``pyqtSignal(...)``."""

    name: str
    arg_types: List[str] = Field(default_factory=list)


class TauSlotSpec(BaseModel):
    """Описание пользовательского Qt-слота ``@pyqtSlot(...)``."""

    name: str
    arg_types: List[str] = Field(default_factory=list)
    body: str = "pass"


class TauWiringRule(BaseModel):
    """Правило связывания сигнала с действием/слотом/звуком/анимацией."""

    source_signal: str          # например "clicked" или "btn_0.clicked"
    target_action: str          # имя слота, звука ("sound:click") или анимации ("anim:shake")


class TauGradientSpec(BaseModel):
    """Конструктор CSS/QSS-градиентов (linear / radial)."""

    kind: str = "none"          # none | linear | radial
    color_start: str = "#3B82F6"
    color_end: str = "#8B5CF6"
    angle_deg: int = Field(default=135, ge=0, le=360)

    def to_qss(self) -> str:
        """Компилирует градиент в валидное выражение ``qlineargradient`` / ``qradialgradient``."""
        if self.kind == "linear":
            rad = math.radians(self.angle_deg)
            x2 = round(0.5 + 0.5 * math.cos(rad), 3)
            y2 = round(0.5 + 0.5 * math.sin(rad), 3)
            x1 = round(1.0 - x2, 3)
            y1 = round(1.0 - y2, 3)
            return f"qlineargradient(x1:{x1}, y1:{y1}, x2:{x2}, y2:{y2}, stop:0 {self.color_start}, stop:1 {self.color_end})"
        if self.kind == "radial":
            return f"qradialgradient(cx:0.5, cy:0.5, radius:0.75, fx:0.5, fy:0.5, stop:0 {self.color_start}, stop:1 {self.color_end})"
        return ""


class TauStateQssSpec(BaseModel):
    """Полный контроль QSS по состояниям Qt (normal, hover, pressed, checked, disabled, focus)."""

    normal: str = ""
    hover: str = ""
    pressed: str = ""
    checked: str = ""
    disabled: str = ""
    focus: str = ""


class TauComponentBlueprint(BaseModel):
    """Полная декларативная спецификация компонента (``.taucomp.json``) для метафреймворка Tau."""

    # Общие метаданные
    class_name: str = "TauRoundButton"
    kind: str = "atom"  # atom | combinator | window | dialog
    base_qt_class: str = "QPushButton"
    category: str = "Inputs"
    description: str = ""

    # Слой 1: TauDecorator (внешний вид, градиенты, QSS по состояниям)
    text: str = ""
    icon_name: str = ""          # qtawesome (fa5s.plus), qt:SP_DialogOkButton или путь к файлу
    active_icon_name: str = ""
    icon_size_px: int = 18
    icon_only: bool = False
    default_variant: str = "accent"
    default_shape: str = "round"
    width_px: int = 0
    height_px: int = 0
    border_radius: int = -1
    custom_bg: str = ""
    custom_fg: str = ""
    custom_border: str = ""
    gradient: TauGradientSpec = Field(default_factory=TauGradientSpec)
    state_qss: TauStateQssSpec = Field(default_factory=TauStateQssSpec)
    custom_qss: str = ""
    use_decorator: bool = True

    # Слой 2: TauAnimator (раздельные анимации по триггерам)
    use_animator: bool = True
    hover_effect: str = "glow"   # none | fade | pulse | glow | lift
    hover_duration_ms: int = 180
    click_effect: str = "pulse"  # none | fade | pulse | shake
    click_duration_ms: int = 150
    show_effect: str = "none"    # none | fade | pulse
    show_duration_ms: int = 220
    anim_easing: str = "OutCubic"
    anim_intensity: float = 1.0

    # Слой 3: TauCompositor (звуки по событиям)
    use_compositor: bool = True
    hover_sound: str = ""
    click_sound: str = "click"

    # Слой 4: TauOrchestrator (состояния, нативные/кастомные сигналы, слоты, wiring)
    use_orchestrator: bool = True
    checkable: bool = False
    signals: List[TauSignalSpec] = Field(default_factory=list)
    slots: List[TauSlotSpec] = Field(default_factory=list)
    wiring: List[TauWiringRule] = Field(default_factory=list)

    # Слой 5: TauCombinator (если собирается сложный виджет из дочерних компонентов библиотеки)
    combinator_layout: str = "horizontal"  # horizontal | vertical | grid
    child_components: List[str] = Field(default_factory=list)

    # Слой 6: TauDataMediator (данные)
    use_data_mediator: bool = False


def _to_snake_case(name: str) -> str:
    s1 = re.sub(r"(.)([A-Z][a-z]+)", r"\1_\2", name)
    return re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", s1).lower()


def compile_blueprint_qss(bp: TauComponentBlueprint, target_selector: Optional[str] = None) -> str:
    """Компилирует полный QSS для виджета с учётом градиента, радиуса и всех псевдосостояний Qt."""
    sel = target_selector or bp.base_qt_class
    base_decls: List[str] = []
    if bp.border_radius >= 0:
        base_decls.append(f"border-radius: {bp.border_radius}px;")
    elif bp.default_shape == "round":
        rad = (min(bp.width_px, bp.height_px) // 2) if (bp.width_px > 0 and bp.height_px > 0) else 22
        base_decls.append(f"border-radius: {rad}px;")

    grad_qss = bp.gradient.to_qss()
    if grad_qss:
        base_decls.append(f"background: {grad_qss};")
    elif bp.custom_bg:
        base_decls.append(f"background-color: {bp.custom_bg};")

    if bp.custom_fg:
        base_decls.append(f"color: {bp.custom_fg};")
    if bp.custom_border:
        base_decls.append(f"border: 1px solid {bp.custom_border};")
    if bp.default_shape == "round":
        base_decls.append("padding: 0px;")
    if bp.state_qss.normal.strip():
        base_decls.append(bp.state_qss.normal.strip())
    if bp.custom_qss.strip():
        base_decls.append(bp.custom_qss.strip())

    blocks: List[str] = []
    if base_decls:
        blocks.append(f"{sel} {{ " + " ".join(base_decls) + " }")
    for pseudo, rules in (
        ("hover", bp.state_qss.hover),
        ("pressed", bp.state_qss.pressed),
        ("checked", bp.state_qss.checked),
        ("disabled", bp.state_qss.disabled),
        ("focus", bp.state_qss.focus),
    ):
        if rules and rules.strip():
            blocks.append(f"{sel}:{pseudo} {{ {rules.strip()} }}")
    return "\n".join(blocks)


class TauGenerator:
    """Подсистема кодогенерации и загрузки библиотеки виджетов внутри ``TauInspector``."""

    @staticmethod
    def render_component_code(bp: TauComponentBlueprint) -> str:
        """Генерирует чистый, самодостаточный Python-модуль компонента со всеми 7 слоями."""
        imports = [
            "from __future__ import annotations",
            "from typing import Optional",
            "from PyQt6.QtCore import QSize, Qt, pyqtSignal, pyqtSlot",
            f"from PyQt6.QtWidgets import {bp.base_qt_class}, QStyle, QWidget",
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
            imports.append("from PyQt6.QtGui import QIcon")
        if bp.use_animator:
            imports.append("from tau.animator.animator import TauAnimationPreset, TauAnimator")
        if bp.use_data_mediator:
            imports.append("from tau.data_mediator.mediator import TauDataMediator")
        bases.append(bp.base_qt_class)

        sig_lines = [f"    {s.name} = pyqtSignal({', '.join(s.arg_types)})" for s in bp.signals]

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
            init_body.append("        self.setFixedSize(48, 48)")

        if bp.use_decorator:
            init_body.append(
                f'        TauDecorator.decorate(self, component="{bp.class_name}", variant=variant, shape=shape)'
            )

        qss_compiled = compile_blueprint_qss(bp, target_selector=bp.base_qt_class)
        if qss_compiled:
            init_body.append(f"        self.setStyleSheet({qss_compiled!r})")

        if bp.icon_name and bp.base_qt_class == "QPushButton":
            init_body.append(f"        self._base_icon = {bp.icon_name!r}")
            init_body.append(f"        self._active_icon = {(bp.active_icon_name or bp.icon_name)!r}")
            init_body.append(f"        self._icon_size_px = {bp.icon_size_px}")
            init_body.append("        self._refresh_tau_icon()")
            init_body.append("        TauThemeEngine.instance().theme_changed.connect(self._refresh_tau_icon)")

        if bp.use_animator:
            init_body.append(
                "        self.animator = TauAnimator(\n"
                "            self,\n"
                f'            hover_preset=TauAnimationPreset(name="{bp.hover_effect}", duration_ms={bp.hover_duration_ms}, easing="{bp.anim_easing}", intensity={bp.anim_intensity}),\n'
                f'            click_preset=TauAnimationPreset(name="{bp.click_effect}", duration_ms={bp.click_duration_ms}, easing="{bp.anim_easing}", intensity={bp.anim_intensity}),\n'
                f'            show_preset=TauAnimationPreset(name="{bp.show_effect}", duration_ms={bp.show_duration_ms}, easing="{bp.anim_easing}", intensity={bp.anim_intensity}),\n'
                "        )"
            )

        if bp.use_data_mediator:
            init_body.append("        self.mediator = TauDataMediator(parent=self)")

        if bp.base_qt_class == "QPushButton" and (bp.use_compositor or bp.checkable):
            init_body.append("        self.clicked.connect(self._on_tau_clicked)")

        # Подключение пользовательского Wiring (нативные/кастомные сигналы -> слоты/звук/анимация)
        for rule in bp.wiring:
            sig_n = rule.source_signal.strip()
            act = rule.target_action.strip()
            if not sig_n or not act:
                continue
            if act.startswith("sound:"):
                snd = act.split(":", 1)[1]
                init_body.append(f"        self.{sig_n}.connect(lambda *_a: self.play_tau_sound({snd!r}))")
            elif act.startswith("anim:"):
                an = act.split(":", 1)[1]
                init_body.append(f"        self.{sig_n}.connect(lambda *_a: self.animator.play_preset(TauAnimationPreset(name={an!r})))")
            else:
                init_body.append(f"        self.{sig_n}.connect(self.{act})")

        extra_methods: List[str] = []
        if bp.icon_name and bp.base_qt_class == "QPushButton":
            extra_methods.extend(
                [
                    "    def _resolve_icon(self, spec: str, color: str) -> QIcon:",
                    '        """Поддерживает qtawesome (fa5s.*), стандартные иконки Qt (qt:SP_*) и файлы."""',
                    "        if spec.startswith('qt:'):",
                    "            sp = getattr(QStyle.StandardPixmap, spec[3:], None)",
                    "            return self.style().standardIcon(sp) if sp is not None else QIcon()",
                    "        if spec.endswith(('.svg', '.png', '.ico')):",
                    "            return QIcon(spec)",
                    "        return TauIconEngine.instance().icon(spec, color)",
                    "",
                    "    def _refresh_tau_icon(self, _theme=None) -> None:",
                    '        """Обновляет иконку в соответствии с активной темой и состоянием."""',
                    "        c = TauThemeEngine.instance().current_theme.colors",
                    "        is_act = self.isChecked() if self.isCheckable() else False",
                    "        ic_name = self._active_icon if is_act else self._base_icon",
                    "        color = c.accent_text if self.property('tauVariant') in ('accent', 'primary') else c.text",
                    "        self.setIcon(self._resolve_icon(ic_name, color))",
                    "        self.setIconSize(QSize(self._icon_size_px, self._icon_size_px))",
                    "",
                ]
            )

        if bp.base_qt_class == "QPushButton" and (bp.use_compositor or bp.checkable):
            click_lines = [
                "    def _on_tau_clicked(self) -> None:",
                '        """Обрабатывает клик: звук и обновление состояния."""',
            ]
            if bp.use_compositor and bp.click_sound:
                click_lines.append(f"        self.play_tau_sound({bp.click_sound!r})")
            if bp.checkable and bp.icon_name:
                click_lines.append("        self._refresh_tau_icon()")
            if bp.use_orchestrator and bp.checkable:
                click_lines.append('        self.set_tau_state("checked", self.isChecked())')
            if len(click_lines) == 2:
                click_lines.append("        pass")
            click_lines.append("")
            extra_methods.extend(click_lines)

        # Пользовательские слоты (@pyqtSlot)
        for sl in bp.slots:
            arg_sig = ", ".join(sl.arg_types)
            arg_params = ", ".join(f"arg{i}: {t}" for i, t in enumerate(sl.arg_types))
            param_str = (", " + arg_params) if arg_params else ""
            extra_methods.extend(
                [
                    f"    @pyqtSlot({arg_sig})",
                    f"    def {sl.name}(self{param_str}) -> None:",
                    f'        """Пользовательский слот {sl.name}."""',
                    f"        {sl.body or 'pass'}",
                    "",
                ]
            )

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
