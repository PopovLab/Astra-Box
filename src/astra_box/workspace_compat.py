"""Адаптер старого API ``WorkSpace`` поверх ``WorkspaceNavigator``.

Переходный слой фазы 3: нужен, чтобы мигрировать потребителей
(``App`` → ``Window`` → ``Pages`` → ``Views``) по одному без правки их кода.
Воспроизводит старый публичный контракт: ``folder()``/``FolderItem``/
observer/``refresh_folder``.

Observer и ``messagebox`` здесь **временны** — уезжают в UI в фазе 4.
"""

from __future__ import annotations

import fnmatch
import zipfile
from pathlib import Path
from typing import Any, Callable, Iterator

from returns.pipeline import is_successful
from returns.result import Failure, Result, Success

from .navigator import LayerNavigator
from .workspace_layers import WorkspaceNavigator

__all__ = [
    "FolderItemAdapter",
    "FolderAdapter",
    "WorkspaceAdapter",
]


def _default_confirm(name: str) -> bool:
    """Подтверждение удаления через tkinter (для GUI)."""
    from tkinter import messagebox

    answer = messagebox.askquestion(
        title="Warning", message=f"Delete {name}?", icon="warning"
    )
    return answer == "yes"


class FolderItemAdapter:
    """Обёртка файла слоя (аналог старого ``WorkSpace.FolderItem``)."""

    def __init__(self, folder: "FolderAdapter", path: Path) -> None:
        self.parent = folder
        self.name = path.name
        self.path = path
        self.model_kind = folder.content_type
        self.on_update: Callable[[], None] | None = None
        self.comment = self._read_comment(path)

    @staticmethod
    def _read_comment(path: Path) -> str:
        if path.suffix == ".zip":
            try:
                with zipfile.ZipFile(path) as archive:
                    return archive.comment.decode("utf-8")
            except Exception:
                return ""
        return ""

    def remove(self) -> bool:
        return self.parent.remove(self)

    def save_model(self, model: Any) -> None:
        if self.path.stem != model.name:
            self.path.unlink()
            self.path = self.path.with_stem(model.name)
        model.save(self.path)
        self.parent.refresh()

    def delete_file(self) -> bool:
        try:
            self.path.unlink()
            return True
        except OSError:
            return False


class FolderAdapter:
    """Обёртка слоя (аналог старого ``WorkSpace.Folder``)."""

    def __init__(self, layer: LayerNavigator, adapter: "WorkspaceAdapter") -> None:
        self.layer = layer
        self.adapter = adapter
        self.title = getattr(layer, "TITLE", layer.NAME)
        self.content_type = getattr(layer, "KIND", "")
        self.location = layer.root.name
        self.required = layer.REQUIRED
        self.sort_direction = getattr(layer, "SORT_DIRECTION", "default")
        self.tag = getattr(layer, "TAG", "top")
        self._observers: set = set()
        self._content: dict[str, FolderItemAdapter] = {}
        self.populate()

    def attach(self, observer: Callable[[str], None]) -> None:
        self._observers.add(observer)

    def detach(self, observer: Callable[[str], None]) -> None:
        self._observers.discard(observer)

    def raise_event(self, event_name: str) -> None:
        for observer in self._observers:
            observer(event_name)

    def populate(self) -> None:
        try:
            self._content = {
                item.name: item
                for item in (
                    FolderItemAdapter(self, path)
                    for path in self.layer.items(
                        reverse=self.sort_direction == "reverse"
                    )
                )
            }
        except Exception as e:
            print(f"{type(e).__name__}: {e}")
            self._content = {}

    def generator(self, pathname: str) -> Iterator[tuple[str, FolderItemAdapter]]:
        for name, item in self._content.items():
            if fnmatch.fnmatch(name, pathname):
                yield name, item

    def _notify_refresh(self, event_name: str = "itemsRefresh") -> None:
        """Сообщает observer'ам и UI-реестру об изменении содержимого."""
        self.raise_event(event_name)
        handler = self.adapter._refresh_handlers.get(self.content_type)
        if handler is not None:
            handler()

    def refresh(self) -> None:
        self.populate()
        self._notify_refresh()

    def remove(self, item: FolderItemAdapter) -> bool:
        if not self.adapter._confirm(item.name):
            return False
        if item.delete_file():
            self._content.pop(item.name, None)
            self._notify_refresh("itemsRemoved")
            return True
        return False


class WorkspaceAdapter:
    """Duck-typed старый ``WorkSpace`` поверх ``WorkspaceNavigator``."""

    kind = "basic_transport"

    def __init__(
        self,
        nav: WorkspaceNavigator,
        *,
        confirm: Callable[[str], bool] | None = None,
    ) -> None:
        self.nav = nav
        self._confirm = confirm or _default_confirm
        # UI-реестр: content_type -> callable перерисовки (см. RackFrame).
        self._refresh_handlers: dict[str, Callable[[], None]] = {}
        self.nav.ensure()
        self.folders: list[FolderAdapter] = [
            FolderAdapter(layer, self) for layer in nav.layers() if layer.exists()
        ]

    @property
    def location(self) -> str:
        return str(self.nav.root)

    def folder(self, content_type: str) -> FolderAdapter | None:
        for folder in self.folders:
            if folder.content_type == content_type:
                return folder
        return None

    def folder_content(self, content_type: str) -> dict[str, FolderItemAdapter] | None:
        folder = self.folder(content_type)
        return folder._content if folder else None

    def get_folder_content_list(self, content_type: str) -> list[str]:
        content = self.folder_content(content_type)
        return list(content.keys()) if content else []

    def get_path(self, content_type: str, sub_path: str | None = None) -> Path | None:
        layer = self.nav.layer_for(content_type)
        if layer is None:
            return None
        loc = layer.root
        if sub_path:
            loc = loc.joinpath(sub_path)
        if not loc.exists():
            loc.mkdir(parents=True, exist_ok=True)
        return loc

    def save_model(self, model: Any) -> Path | None:
        return self.nav.save(model)

    def load_model(self, file_name: str | Path) -> Any:
        return self.nav.load(file_name)

    def register_refresh(
        self, content_type: str, handler: Callable[[], None]
    ) -> None:
        """Регистрирует UI-обновление слоя (реестр вьюх ``RackFrame``)."""
        self._refresh_handlers[content_type] = handler

    def refresh_folder(self, content_type: str) -> None:
        folder = self.folder(content_type)
        if folder:
            folder.refresh()

    def get_last_task(self) -> Any:
        return self.nav.races.load_last_task()

    def save_last_task(self, task: Any) -> None:
        self.nav.races.save_last_task(task)

    @property
    def path(self) -> Result[Path, str]:
        if self.nav.root.exists() and self.nav.root.is_dir():
            return Success(self.nav.root)
        return Failure("Workspace directory is no longer accessible")

    def join_path(self, *parts: str) -> Result[Path, str]:
        return self.path.bind(lambda base: Success(base.joinpath(*parts)))

    def get_help_path(self) -> Path | None:
        res = self.join_path("doc/html/publish/index.html")
        return res.unwrap() if is_successful(res) else None

    def get_ReadMe(self) -> str:
        return self.nav.read_readme()

    def temp_folder_location(self, tmp_folder: str) -> Result[Path, str]:
        return self.join_path("tmp", tmp_folder)

    def get_spectrum_dat_file_path(self, fn: str) -> Result[Path, str]:
        return self.nav.spectrum_data_path(fn)

    def load_spectrum_data(self, spectrum_model: Any) -> Result:
        return self.nav.load_spectrum_data(spectrum_model)
