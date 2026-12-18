#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

PORT="${1:-8088}"
QT_QPA_PLATFORM=offscreen .venv/bin/sphinx-build -b html docs docs/_build/html

echo "Локальная документация ReadTheDocs (Alabaster) доступна по адресу: http://127.0.0.1:${PORT}/"
exec .venv/bin/python -m http.server "$PORT" --bind 127.0.0.1 --directory docs/_build/html
