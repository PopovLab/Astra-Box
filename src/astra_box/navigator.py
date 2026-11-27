"""Навигация по workspace: только пути и файловая система.

Слой намеренно **stateless** и без зависимостей: ни моделей, ни IO, ни событий,
ни UI. Корень workspace задаёт вызывающий (app читает его из
``History``/``Config``) — навигатор не знает про настройки и окружение.

Иерархия классов::

    Navigator              # база: папка слоя + path()
    └── LayerNavigator     # обобщённый слой-папка: EXT + items()
        └── RacesNavigator # слой races: .zip + last_task

Типизированные слои (знающие модели) и фасад ``WorkspaceNavigator`` —
в ``workspace_layers.py``.

Раскладка workspace — один корень с подпапками-слоями::

    <root>/exp/*.exp
    <root>/equ/*.equ
    <root>/sbr/*.f|*.f90
    <root>/ray_tracing/*.rt
    <root>/frtc/*.frtc
    <root>/spectrum/*.spm
    <root>/races/*.zip  (+ файл last_task)
    <root>/{tmp,spectrum_data,doc}/…            # служебные

Кэша нет: каждый ``items()`` перечитывает ФС через ``os.scandir``.
"""

from __future__ import annotations

import os
from pathlib import Path

__all__ = [
    "Navigator",
    "LayerNavigator",
    "RacesNavigator",
]


class Navigator:
    """Собственная папка слоя + склейка путей. Stateless.

    ``root`` — папка самого слоя (напр. ``<workspace>/exp``). Обязателен:
    настройки/окружение разбирает app, а не навигатор.
    """

    def __init__(self, root: str | Path) -> None:
        self.root = Path(root).expanduser()

    def path(self, *parts: str) -> Path:
        """Путь относительно папки слоя (без аргументов — сама папка)."""
        return self.root.joinpath(*parts)


class LayerNavigator(Navigator):
    """Обобщённый слой-папка с фиксированным набором расширений.

    ``EXT`` — допустимые расширения файлов слоя (``()`` — любые).
    ``REQUIRED`` — создаётся ли папка при ``WorkspaceNavigator.ensure()``.
    """

    NAME: str = ""
    REQUIRED: bool = False
    EXT: tuple[str, ...] = ()

    def __init__(
        self,
        root: str | Path,
        *,
        ext: tuple[str, ...] | None = None,
        name: str = "",
        required: bool | None = None,
    ) -> None:
        super().__init__(root)
        if ext is not None:
            self.EXT = tuple(ext)
        if name:
            self.NAME = name
        if required is not None:
            self.REQUIRED = required

    def exists(self) -> bool:
        """Существует ли папка слоя."""
        return self.root.is_dir()

    def ensure(self) -> Path:
        """Создаёт папку слоя (и родителей), если её нет. Возвращает путь."""
        self.root.mkdir(parents=True, exist_ok=True)
        return self.root

    def _accept(self, name: str) -> bool:
        if not self.EXT:
            return True
        return Path(name).suffix in self.EXT

    def items(self, reverse: bool = False) -> list[Path]:
        """Файлы слоя с допустимыми расширениями, сортировка по имени.

        ``reverse=True`` — обратный порядок (для слоя ``races``).
        """
        if not self.root.is_dir():
            return []
        with os.scandir(self.root) as entries:
            paths = [
                Path(entry.path)
                for entry in entries
                if entry.is_file() and self._accept(entry.name)
            ]
        paths.sort(key=lambda p: p.name, reverse=reverse)
        return paths

    def names(self, reverse: bool = False) -> list[str]:
        """Имена файлов слоя (с расширением)."""
        return [p.name for p in self.items(reverse=reverse)]

    def find(self, name: str) -> Path | None:
        """Файл слоя по имени (с расширением) или ``None``."""
        for path in self.items():
            if path.name == name:
                return path
        return None


class RacesNavigator(LayerNavigator):
    """Слой результатов расчётов (``races``): ``.zip`` + ``last_task``."""

    EXT = (".zip",)
    REQUIRED = True

    def last_task_path(self) -> Path:
        """Файл последнего задания: ``<races>/last_task``."""
        return self.path("last_task")

