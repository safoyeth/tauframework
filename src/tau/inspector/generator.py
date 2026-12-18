# -*- coding: utf-8 -*-
"""TauInspector.generator — генерация чистых Python-модулей атомов, комбинаторов и тестов."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import List, Optional, Tuple

from pydantic import BaseModel, Field


class TauSignalSpec(BaseModel):
    name: str
    arg_types: List[str] = Field(default_factory=list)


class TauComponentBlueprint(BaseModel):
    """Спецификация нового компонента (.taucomp.json) для мастера New -> Atom / Combinator."""

    class_name: str
    kind: str = "atom"  # atom | combinator | window | dialog
    base_qt_class: str = "QWidget"
    category: str = "Inputs"
    description: str = ""
    default_variant: str = "default"
    default_shape: str = "rect"
    use_decorator: bool = True
    use_animator: bool = False
    use_compositor: bool = False
    use_orchestrator: bool = True
    use_data_mediator: bool = False
    signals: List[TauSignalSpec] = Field(default_factory=list)


def _to_snake_case(name: str) -> str:
    s1 = re.sub(r"(.)([A-Z][a-z]+)", r"\1_\2", name)
    return re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", s1).lower()


class TauGenerator:
    """Подсистема кодогенерации внутри TauInspector."""

    @staticmethod
    def render_component_code(bp: TauComponentBlueprint) -> str:
        imports = [
            "from __future__ import annotations",
            "from typing import Optional",
            "from PyQt6.QtCore import pyqtSignal",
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
        if bp.use_animator:
            imports.append("from tau.animator.animator import TauAnimator")
        if bp.use_data_mediator:
            imports.append("from tau.data_mediator.mediator import TauDataMediator")
        bases.append(bp.base_qt_class)

        sig_lines = []
        for sig in bp.signals:
            args = ", ".join(sig.arg_types)
            sig_lines.append(f"    {sig.name} = pyqtSignal({args})")

        init_body = ["        super().__init__(parent)"]
        if bp.use_decorator:
            init_body.append(
                f'        TauDecorator.decorate(self, component="{bp.class_name}", variant=variant, shape=shape)'
            )
            if bp.default_shape == "round":
                init_body.append("        if shape == \"round\": self.setFixedSize(40, 40)")
        if bp.use_animator:
            init_body.append("        self.animator = TauAnimator(self)")
        if bp.use_data_mediator:
            init_body.append("        self.mediator = TauDataMediator(parent=self)")

        doc = bp.description or f"Компонент {bp.class_name} ({bp.kind}, категория {bp.category})."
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
        ]
        return "\n".join(lines)

    @classmethod
    def generate_files(cls, bp: TauComponentBlueprint, target_dir: Path | str) -> Tuple[Path, Path]:
        out_dir = Path(target_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        stem = _to_snake_case(bp.class_name)
        py_path = out_dir / f"{stem}.py"
        spec_path = out_dir / f"{stem}.taucomp.json"
        py_path.write_text(cls.render_component_code(bp), encoding="utf-8")
        spec_path.write_text(json.dumps(bp.model_dump(mode="json"), ensure_ascii=False, indent=2), encoding="utf-8")
        return py_path, spec_path
