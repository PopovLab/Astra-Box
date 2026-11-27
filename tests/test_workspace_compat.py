"""Фаза 3B: headless-тесты адаптера ``astra_box.workspace_compat``.

Проверяют совместимость со старым API ``WorkSpace`` (folder/observer/
``refresh_folder``/``messagebox`` через ``confirm``). Без GUI, WSL, ASTRA.
"""

from pathlib import Path

from returns.pipeline import is_successful

from AstraBox.Models.FRTCModel import FRTCModel
from AstraBox.Task import Task
from astra_box.workspace_compat import (
    FolderAdapter,
    FolderItemAdapter,
    WorkspaceAdapter,
)
from astra_box.workspace_layers import WorkspaceNavigator


def make_adapter(tmp_path: Path, *, confirm=lambda name: True) -> WorkspaceAdapter:
    return WorkspaceAdapter(WorkspaceNavigator(tmp_path), confirm=confirm)


def test_location_and_required_folders(tmp_path):
    adapter = make_adapter(tmp_path)
    assert adapter.location == str(tmp_path)
    kinds = [folder.content_type for folder in adapter.folders]
    assert kinds == ["ExpModel", "EquModel", "SbrModel", "RaceModel"]


def test_optional_folders_present(tmp_path):
    nav = WorkspaceNavigator(tmp_path)
    nav.rt.ensure()
    nav.frtc.ensure()
    nav.spectrum.ensure()
    adapter = WorkspaceAdapter(nav, confirm=lambda name: True)
    kinds = [folder.content_type for folder in adapter.folders]
    assert kinds == [
        "ExpModel",
        "EquModel",
        "SbrModel",
        "RTModel",
        "FRTCModel",
        "SpectrumModel",
        "RaceModel",
    ]


def test_folder_metadata(tmp_path):
    adapter = make_adapter(tmp_path)
    folder = adapter.folder("ExpModel")
    assert isinstance(folder, FolderAdapter)
    assert folder.title == "Experiments"
    assert folder.location == "exp"
    assert folder.tag == "top"
    assert adapter.folder("Nope") is None


def test_refresh_and_observer(tmp_path):
    adapter = make_adapter(tmp_path)
    folder = adapter.folder("ExpModel")
    events = []
    folder.attach(lambda event: events.append(event))
    (tmp_path / "exp" / "x.exp").write_text("D", encoding="utf-8")
    adapter.refresh_folder("ExpModel")
    assert "x.exp" in adapter.get_folder_content_list("ExpModel")
    assert events == ["itemsRefresh"]


def test_generator(tmp_path):
    adapter = make_adapter(tmp_path)
    (tmp_path / "exp" / "x.exp").write_text("D", encoding="utf-8")
    folder = adapter.folder("ExpModel")
    folder.populate()
    assert [name for name, _ in folder.generator("x.exp")] == ["x.exp"]
    assert [name for name, _ in folder.generator("*.exp")] == ["x.exp"]
    assert list(folder.generator("nope.exp")) == []


def test_folder_content_and_list(tmp_path):
    adapter = make_adapter(tmp_path)
    (tmp_path / "exp" / "x.exp").write_text("D", encoding="utf-8")
    adapter.refresh_folder("ExpModel")
    content = adapter.folder_content("ExpModel")
    assert isinstance(content["x.exp"], FolderItemAdapter)
    assert adapter.folder_content("Nope") is None
    assert adapter.get_folder_content_list("Nope") == []


def test_get_path_creates_dir(tmp_path):
    adapter = make_adapter(tmp_path)
    path = adapter.get_path("ExpModel", "sub")
    assert path == tmp_path / "exp" / "sub"
    assert path.is_dir()
    assert adapter.get_path("Nope") is None


def test_save_and_load_model(tmp_path):
    adapter = make_adapter(tmp_path)
    adapter.save_model(FRTCModel(name="f1"))
    assert (tmp_path / "frtc" / "f1.frtc").exists()
    loaded = adapter.load_model("f1.frtc")
    assert is_successful(loaded)
    assert loaded.unwrap().name == "f1"


def test_folder_item_save_model_renames(tmp_path):
    nav = WorkspaceNavigator(tmp_path)
    nav.frtc.ensure()
    adapter = WorkspaceAdapter(nav, confirm=lambda name: True)
    adapter.save_model(FRTCModel(name="old"))
    folder = adapter.folder("FRTCModel")
    folder.populate()
    folder._content["old.frtc"].save_model(FRTCModel(name="new"))
    assert (tmp_path / "frtc" / "new.frtc").exists()
    assert not (tmp_path / "frtc" / "old.frtc").exists()


def test_remove_confirmed(tmp_path):
    adapter = make_adapter(tmp_path, confirm=lambda name: True)
    (tmp_path / "exp" / "x.exp").write_text("D", encoding="utf-8")
    folder = adapter.folder("ExpModel")
    folder.populate()
    events = []
    folder.attach(lambda event: events.append(event))
    assert folder._content["x.exp"].remove() is True
    assert not (tmp_path / "exp" / "x.exp").exists()
    assert events == ["itemsRemoved"]


def test_register_refresh_handler(tmp_path):
    adapter = make_adapter(tmp_path)
    calls = []
    adapter.register_refresh("ExpModel", lambda: calls.append("refresh"))
    (tmp_path / "exp" / "x.exp").write_text("D", encoding="utf-8")
    adapter.refresh_folder("ExpModel")
    assert calls == ["refresh"]

    folder = adapter.folder("ExpModel")
    folder.populate()
    assert folder._content["x.exp"].remove() is True
    assert calls == ["refresh", "refresh"]


def test_remove_cancelled(tmp_path):
    adapter = make_adapter(tmp_path, confirm=lambda name: False)
    (tmp_path / "exp" / "x.exp").write_text("D", encoding="utf-8")
    folder = adapter.folder("ExpModel")
    folder.populate()
    assert folder._content["x.exp"].remove() is False
    assert (tmp_path / "exp" / "x.exp").exists()


def test_service_paths(tmp_path):
    adapter = make_adapter(tmp_path)
    res = adapter.join_path("race_data.zip")
    assert is_successful(res)
    assert res.unwrap() == tmp_path / "race_data.zip"
    assert adapter.temp_folder_location("run").unwrap() == tmp_path / "tmp" / "run"
    assert adapter.get_help_path() == tmp_path / "doc" / "html" / "publish" / "index.html"
    assert adapter.get_ReadMe() == "No README file"


def test_last_task(tmp_path):
    adapter = make_adapter(tmp_path)
    adapter.save_last_task(Task(exp="e.exp"))
    assert adapter.get_last_task().exp == "e.exp"
