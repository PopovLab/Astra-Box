"""Типизированные слои workspace: каждый слой читает и пишет свою модель.

База ``Navigator``/``LayerNavigator`` (только пути) живёт в ``navigator.py``;
здесь — model-aware надстройка. Разные слои пишут модель по-разному
(текст / json-dump / zip), поэтому IO разнесён по подклассам, а не свален в
общий ``match``. Отдельного ``Storage`` нет.

Слои::

    ModelLayer(LayerNavigator)
    ├── ExpLayer       .exp    текст
    ├── EquLayer       .equ    текст
    ├── SbrLayer       .f/.f90 текст
    ├── RtLayer        .rt     JSON (RTModel, save_to_json)
    ├── FrtcLayer      .frtc   json-dump (pydantic)
    └── SpectrumLayer  .spm    json-dump (pydantic, construct_new)
    RacesLayer(RacesNavigator) .zip  RaceModel + last_task

Фасад ``WorkspaceNavigator`` — одна точка входа ко всем слоям и служебным
путям/операциям workspace.
"""

from __future__ import annotations

import uuid
from pathlib import Path
from typing import Any, Iterator

from returns.result import Failure, Result, Success

from AstraBox.Models.EquModel import EquModel
from AstraBox.Models.ExpModel import ExpModel
from AstraBox.Models.FRTCModel import FRTCModel
from AstraBox.Models.RTModel import RTModel
from AstraBox.Models.RaceModel import RaceModel
from AstraBox.Models.SbrModel import SbrModel
from AstraBox.Models.SpectrumModel_v2 import SpectrumModel
from AstraBox.Task import Task

from .navigator import LayerNavigator, RacesNavigator

__all__ = [
    "ModelLayer",
    "ExpLayer",
    "EquLayer",
    "SbrLayer",
    "RtLayer",
    "FrtcLayer",
    "SpectrumLayer",
    "RacesLayer",
    "WorkspaceNavigator",
]


def new_name() -> str:
    """Имя новой модели (как в ``ModelFactory.random_name``)."""
    return "new_" + str(uuid.uuid4())[0:4]


class ModelLayer(LayerNavigator):
    """Слой, умеющий читать/писать свою модель.

    ``MODEL`` — класс модели, ``KIND`` — строковый вид (как ``content_type`` в
    старом ``WorkSpace``). Способ записи задаётся ``_write`` и переопределяется
    для json-моделей.
    """

    MODEL: type | None = None
    KIND: str = ""
    TITLE: str = ""
    TAG: str = "top"
    SORT_DIRECTION: str = "default"

    def _resolve(self, name: str | Path) -> Path:
        """Абсолютный путь — как есть; иначе — внутри папки слоя."""
        path = Path(name)
        return path if path.is_absolute() else self.path(name)

    def _write(self, model: Any, path: Path) -> None:
        """Запись по умолчанию — сырой текст (``save_to_file``)."""
        model.save_to_file(path)

    def load(self, name: str | Path) -> Any:
        """Читает модель из файла слоя (``MODEL.from_file``)."""
        return self.MODEL.from_file(self._resolve(name))

    def _path_for(self, model: Any, name: str | None) -> Path:
        stem = Path(name).stem if name is not None else Path(model.name).stem
        return self.path(f"{stem}{self.EXT[0]}")

    def save(self, model: Any, name: str | None = None) -> Path:
        """Пишет модель в файл слоя. ``name`` — имя (стем) вместо ``model.name``."""
        path = self._path_for(model, name)
        self.ensure()
        self._write(model, path)
        return path

    def delete(self, name: str | Path) -> bool:
        """Удаляет файл слоя (без подтверждения — оно в UI)."""
        path = self._resolve(name)
        if path.is_file():
            path.unlink()
            return True
        return False


class ExpLayer(ModelLayer):
    MODEL = ExpModel
    KIND = "ExpModel"
    NAME = "exp"
    TITLE = "Experiments"
    REQUIRED = True
    EXT = (".exp",)


class EquLayer(ModelLayer):
    MODEL = EquModel
    KIND = "EquModel"
    NAME = "equ"
    TITLE = "Equlibrium"
    REQUIRED = True
    EXT = (".equ",)


class SbrLayer(ModelLayer):
    MODEL = SbrModel
    KIND = "SbrModel"
    NAME = "sbr"
    TITLE = "Subroutine"
    REQUIRED = True
    EXT = (".f", ".f90")


class RtLayer(ModelLayer):
    MODEL = RTModel
    KIND = "RTModel"
    NAME = "rt"
    TITLE = "Ray Tracing Configurations"
    EXT = (".rt",)

    def load(self, name: str | Path) -> RTModel:
        return RTModel(path=self._resolve(name))

    def save(self, model: RTModel, name: str | None = None) -> Path:
        path = self._path_for(model, name)
        self.ensure()
        model.path = path
        model.save_to_json()
        return path


class FrtcLayer(ModelLayer):
    MODEL = FRTCModel
    KIND = "FRTCModel"
    NAME = "frtc"
    TITLE = "FRTC Configurations"
    EXT = (".frtc",)

    def _write(self, model: FRTCModel, path: Path) -> None:
        model.save(path)

    def create(self) -> FRTCModel:
        return FRTCModel(name=new_name())


class SpectrumLayer(ModelLayer):
    MODEL = SpectrumModel
    KIND = "SpectrumModel"
    NAME = "spectrum"
    TITLE = "Spectrums"
    EXT = (".spm",)

    def _write(self, model: SpectrumModel, path: Path) -> None:
        model.save(path)

    def create(self, spectrum_type: str | None = None) -> SpectrumModel:
        return SpectrumModel.construct_new(new_name(), spectrum_type)


class RacesLayer(RacesNavigator):
    """Слой результатов расчётов: zip-модели + ``last_task``."""

    MODEL = RaceModel
    KIND = "RaceModel"
    NAME = "races"
    TITLE = "Race history"
    TAG = "bottom"
    SORT_DIRECTION = "reverse"

    def load(self, name: str | Path) -> RaceModel:
        return RaceModel(path=self._resolve(name))

    def load_last_task(self) -> Task:
        """Последнее задание (``<races>/last_task``) или пустой ``Task``."""
        path = self.last_task_path()
        if path.exists():
            with path.open(mode="r") as file:
                return Task.load(file.read())
        return Task()

    def save_last_task(self, task: Task) -> None:
        self.ensure()
        self.last_task_path().write_text(task.dump(), encoding="utf-8")


class WorkspaceNavigator:
    """Одна точка входа ко всем слоям workspace и служебным операциям.

    Каждому слою соответствует типизированный :class:`ModelLayer` с папкой
    ``<root>/<SUBDIR>``. Необязательные слои (``ray_tracing``, ``frtc``,
    ``spectrum``) не создаются автоматически.
    """

    def __init__(self, root: str | Path) -> None:
        self.root = Path(root).expanduser()
        self.exp = ExpLayer(self.root / "exp")
        self.equ = EquLayer(self.root / "equ")
        self.sbr = SbrLayer(self.root / "sbr")
        self.rt = RtLayer(self.root / "ray_tracing")
        self.frtc = FrtcLayer(self.root / "frtc")
        self.spectrum = SpectrumLayer(self.root / "spectrum")
        self.races = RacesLayer(self.root / "races")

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

    # --- диспетчеризация по виду/расширению ------------------------------

    def layer_for(self, kind: str) -> LayerNavigator | None:
        """Слой по ``content_type`` (``'ExpModel'``, ``'FRTCModel'``, …)."""
        for layer in self.layers():
            if getattr(layer, "KIND", "") == kind:
                return layer
        return None

    def layer_for_ext(self, ext: str) -> LayerNavigator | None:
        """Слой по расширению файла (``'.frtc'``, ``'.zip'``, …)."""
        for layer in self.layers():
            if ext in layer.EXT:
                return layer
        return None

    def load(self, file_name: str | Path) -> Any:
        """Читает модель по расширению (замена ``WorkSpace.load_model``)."""
        path = Path(file_name)
        layer = self.layer_for_ext(path.suffix)
        if layer is None:
            raise Exception(f"Неподдерживаемое расширение: {path.suffix}")
        return layer.load(path)

    def save(self, model: Any, name: str | None = None) -> Path | None:
        """Пишет модель в её слой по типу модели (замена ``save_model``)."""
        layer = self.layer_for(type(model).__name__)
        if layer is None:
            return None
        return layer.save(model, name)

    def create(self, kind: str, *args: Any, **kwargs: Any) -> Any:
        """Создаёт новую модель вида ``kind`` (где применимо)."""
        layer = self.layer_for(kind)
        if layer is None or not hasattr(layer, "create"):
            return None
        return layer.create(*args, **kwargs)

    # --- служебные пути и операции ---------------------------------------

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

    def read_readme(self) -> str:
        """Текст README workspace (или ``'No README file'``)."""
        path = self.readme_path()
        if path.exists():
            with path.open(mode="r", encoding="utf-8") as file:
                return file.read()
        return "No README file"

    def spectrum_data_path(self, fn: str | Path) -> Result[Path, str]:
        """Путь к файлу спектра: абсолютный как есть, иначе в ``spectrum_data``."""
        path = Path(fn)
        if path.is_absolute():
            return Success(path) if path.exists() else Failure(f"{path} was not found")
        candidate = self.spectrum_data_dir() / fn
        if candidate.exists():
            return Success(candidate)
        return Failure(f"{candidate} was not found")

    def load_spectrum_data(self, spectrum_model: Any) -> Result:
        """Данные спектра (gauss — из модели, иначе — из файла)."""
        if spectrum_model.spectrum:
            if spectrum_model.spectrum.kind == "gauss_spectrum":
                return spectrum_model.spectrum.get_spectrum_data()
            path = self.spectrum_data_path(spectrum_model.spectrum.source)
            return path.bind(
                lambda base: spectrum_model.spectrum.load_spectrum_data(base)
            )
        return Failure("Spectrum is None")
