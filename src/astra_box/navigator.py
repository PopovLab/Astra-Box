"""Навигация по workspace: только пути и файловая система.

Слой намеренно **stateless** и без зависимостей: ни моделей, ни IO, ни событий,
ни UI. Корень workspace задаёт вызывающий (app читает его из
``History``/``Config``) — навигатор не знает про настройки и окружение.

Иерархия классов::

    Navigator              # база: папка слоя + path()
    └── LayerNavigator     # обобщённый слой-папка: EXT + items()
        └── RacesNavigator # слой races: .zip + last_task

    WorkspaceNavigator     # фасад: nav.exp / nav.equ / … / nav.races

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
    "WorkspaceNavigator",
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


class WorkspaceNavigator:
    """Одна точка входа ко всем слоям workspace.

    Каждому слою соответствует свой :class:`LayerNavigator` с папкой
    ``<root>/<SUBDIR>``. Необязательные слои (``ray_tracing``, ``frtc``,
    ``spectrum``) не создаются автоматически.
    """

    def __init__(self, root: str | Path) -> None:
        self.root = Path(root).expanduser()
        self.exp = LayerNavigator(
            self.root / "exp", ext=(".exp",), name="exp", required=True
        )
        self.equ = LayerNavigator(
            self.root / "equ", ext=(".equ",), name="equ", required=True
        )
        self.sbr = LayerNavigator(
            self.root / "sbr", ext=(".f", ".f90"), name="sbr", required=True
        )
        self.rt = LayerNavigator(
            self.root / "ray_tracing", ext=(".rt",), name="rt"
        )
        self.frtc = LayerNavigator(
            self.root / "frtc", ext=(".frtc",), name="frtc"
        )
        self.spectrum = LayerNavigator(
            self.root / "spectrum", ext=(".spm",), name="spectrum"
        )
        self.races = RacesNavigator(self.root / "races", name="races")

    def layers(self) -> list[LayerNavigator]:
        """Все слои в порядке каталога."""
        return [
            self.exp,
            self.equ,
            self.sbr,
            self.rt,
            self.frtc,
            self.spectrum,
            self.races,
        ]

    def ensure(self) -> "WorkspaceNavigator":
        """Создаёт папки только ``REQUIRED``-слоёв. Возвращает self."""
        for layer in self.layers():
            if layer.REQUIRED:
                layer.ensure()
        return self

    def is_workspace(self) -> bool:
        """Существует ли корень workspace."""
        return self.root.is_dir()

    # --- служебные пути --------------------------------------------------

    def tmp(self, name: str) -> Path:
        """Путь во временной папке: ``<root>/tmp/<name>``."""
        return self.root / "tmp" / name

    def spectrum_data_dir(self) -> Path:
        """Папка спектральных данных: ``<root>/spectrum_data``."""
        return self.root / "spectrum_data"

    def doc_dir(self) -> Path:
        """Папка документации: ``<root>/doc``."""
        return self.root / "doc"

    def help_path(self) -> Path:
        """HTML-справка: ``<root>/doc/html/publish/index.html``."""
        return self.doc_dir() / "html" / "publish" / "index.html"

    def readme_path(self) -> Path:
        """README workspace: ``<root>/README.md``."""
        return self.root / "README.md"
