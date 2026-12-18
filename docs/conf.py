# -*- coding: utf-8 -*-
"""Конфигурация Sphinx для локального и облачного ReadTheDocs (тема Alabaster в стиле requests)."""

from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

# Headless-режим Qt для безопасного импорта PyQt6 при генерации autodoc
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

project = "Tau Framework"
copyright = "2026, safoyeth"
author = "safoyeth"
release = "0.1.0"

extensions = [
    "sphinx.ext.autodoc",
    "sphinx.ext.napoleon",
    "sphinx.ext.viewcode",
    "sphinx.ext.intersphinx",
    "myst_parser",
]

templates_path = ["_templates"]
exclude_patterns = ["_build", "Thumbs.db", ".DS_Store"]
language = "ru"

# Классическая тема Alabaster (стиль документации Python requests / Flask)
html_theme = "alabaster"
html_static_path = ["_static"]

html_theme_options = {
    "description": "7-слойный модульный UI-фреймворк поверх PyQt6 и QtAwesome с дизайн-системами и Tau Studio.",
    "github_user": "safoyeth",
    "github_repo": "tauframework",
    "github_button": True,
    "github_banner": False,
    "fixed_sidebar": True,
    "sidebar_collapse": False,
    "page_width": "1060px",
    "sidebar_width": "240px",
    "font_family": "'Georgia', 'Times New Roman', serif",
    "head_font_family": "'Georgia', 'Times New Roman', serif",
    "code_font_family": "'JetBrains Mono', 'DejaVu Sans Mono', monospace",
    "anchor": "#3B82F6",
    "link": "#1D4ED8",
    "link_hover": "#1E40AF",
}

html_sidebars = {
    "**": [
        "about.html",
        "navigation.html",
        "relations.html",
        "searchbox.html",
    ]
}

autodoc_member_order = "bysource"
autodoc_typehints = "description"
napoleon_google_docstring = True
napoleon_numpy_docstring = True
napoleon_include_init_with_doc = True
