"""Пути проекта, не зависящие от текущего каталога (cwd).

``data/`` — пользовательские данные Astra-Box (``config.json``, ``history.json``,
``geo.ini``). Исторически они читались относительно cwd; теперь путь считается
от корня репозитория. Переменная окружения ``ASTRA_BOX_DATA_DIR`` перекрывает
каталог данных (тесты, агенты, нестандартная установка).
"""

from __future__ import annotations

import os
from pathlib import Path

# src/astra_box/appdata/paths.py -> appdata -> astra_box -> src -> корень репозитория
_REPO_ROOT = Path(__file__).resolve().parents[3]


def repo_root() -> Path:
    """Корень репозитория (где лежат ``pyproject.toml``, ``data/``, ``Images/``)."""
    return _REPO_ROOT


def data_dir() -> Path:
    """Каталог пользовательских данных (``config.json``, ``history.json``, ``geo.ini``)."""
    override = os.environ.get("ASTRA_BOX_DATA_DIR")
    if override:
        return Path(override).expanduser()
    return repo_root() / "data"


def images_dir() -> Path:
    """Каталог картинок интерфейса (``Images/`` в репозитории)."""
    return repo_root() / "Images"
