"""Фаза 0: фиксация поведения текущего ``WorkSpace``.

Тесты headless: не требуют дисплея, WSL и ASTRA. Проверяют каталог папок,
работу с содержимым, IO моделей (FRTC/Spectrum/Exp), last_task, README/help,
spectrum-данные, комментарий zip и событийный контракт ``Folder``.

Это «снимок» поведения перед рефакторингом на ``Navigator`` (см.
``TODO/src-astra-box-navigator.md``). Если поведение меняется осознанно —
тесты обновляются вместе с ним.
"""

import zipfile
from pathlib import Path

import pytest
from returns.pipeline import is_successful

from AstraBox.Models.ExpModel import ExpModel
from AstraBox.Models.FRTCModel import FRTCModel
from AstraBox.Models.SpectrumModel_v2 import SpectrumModel
from AstraBox.Task import Task
from AstraBox.WorkSpace import FolderItem, WorkSpace


def make_workspace(tmp_path: Path, extra: tuple[str, ...] = ()) -> WorkSpace:
    """Создаёт WorkSpace в temp-каталоге.

    ``extra`` — необязательные подпапки (``frtc``, ``spectrum``, ``races`` …),
    которые надо создать **до** открытия workspace: ``open()`` подхватывает
    только уже существующие необязательные папки.
    """
    for name in extra:
        (tmp_path / name).mkdir(parents=True, exist_ok=True)
    return WorkSpace(str(tmp_path))


# --- каталог и папки ------------------------------------------------------

def test_creates_required_folders(tmp_path):
    ws = make_workspace(tmp_path)
    kinds = {f.content_type for f in ws.folders}
    assert {"ExpModel", "EquModel", "SbrModel"} <= kinds
    for name in ("exp", "equ", "sbr"):
        assert (tmp_path / name).is_dir()


def test_optional_folders_absent_on_fresh_workspace(tmp_path):
    ws = make_workspace(tmp_path)
    kinds = {f.content_type for f in ws.folders}
    # Обязательные папки есть сразу, необязательные — только если существуют.
    assert "FRTCModel" not in kinds
    assert "RaceModel" in kinds
    assert ws.folder("FRTCModel") is None
    assert ws.folder_content("FRTCModel") is None
    assert ws.get_folder_content_list("FRTCModel") == []
    assert ws.get_path("FRTCModel") is None
    assert ws.get_path("RaceModel") == tmp_path / "races"


def test_optional_folder_present_when_dir_exists(tmp_path):
    ws = make_workspace(tmp_path, extra=("frtc",))
    assert ws.folder("FRTCModel") is not None
    assert ws.get_path("FRTCModel") == tmp_path / "frtc"


def test_location_is_absolute_string(tmp_path):
    ws = make_workspace(tmp_path)
    assert ws.location == str(tmp_path)


# --- содержимое папок -----------------------------------------------------

def test_folder_content_and_list(tmp_path):
    ws = make_workspace(tmp_path)
    (tmp_path / "exp" / "a.exp").write_text("! test\n", encoding="utf-8")
    ws.refresh_folder("ExpModel")
    assert ws.get_folder_content_list("ExpModel") == ["a.exp"]
    item = ws.folder_content("ExpModel")["a.exp"]
    assert isinstance(item, FolderItem)
    assert item.model_kind == "ExpModel"
    assert item.path == tmp_path / "exp" / "a.exp"


def test_folder_skips_gitignore(tmp_path):
    ws = make_workspace(tmp_path)
    (tmp_path / "exp" / ".gitignore").write_text("", encoding="utf-8")
    (tmp_path / "exp" / "a.exp").write_text("! test\n", encoding="utf-8")
    ws.refresh_folder("ExpModel")
    assert ws.get_folder_content_list("ExpModel") == ["a.exp"]


def test_get_path_creates_subdir(tmp_path):
    ws = make_workspace(tmp_path)
    p = ws.get_path("ExpModel", "sub")
    assert p == tmp_path / "exp" / "sub"
    assert p.is_dir()


def test_folder_raise_event(tmp_path):
    ws = make_workspace(tmp_path)
    folder = ws.folder("ExpModel")
    seen: list[str] = []
    folder.attach(lambda name: seen.append(name))
    (tmp_path / "exp" / "b.exp").write_text("! x\n", encoding="utf-8")
    folder.refresh()
    assert "itemsRefresh" in seen
    assert "b.exp" in ws.get_folder_content_list("ExpModel")


def test_folder_item_zip_comment(tmp_path):
    ws = make_workspace(tmp_path, extra=("races",))
    zip_path = tmp_path / "races" / "r.zip"
    with zipfile.ZipFile(zip_path, "w") as z:
        z.writestr("a.txt", "x")
        z.comment = b"my comment"
    ws.refresh_folder("RaceModel")
    item = ws.folder_content("RaceModel")["r.zip"]
    assert item.comment == "my comment"


def test_folder_item_non_zip_has_empty_comment(tmp_path):
    ws = make_workspace(tmp_path)
    (tmp_path / "exp" / "a.exp").write_text("! x\n", encoding="utf-8")
    ws.refresh_folder("ExpModel")
    assert ws.folder_content("ExpModel")["a.exp"].comment == ""


# --- IO моделей -----------------------------------------------------------

def test_save_and_load_frtc_model(tmp_path):
    ws = make_workspace(tmp_path, extra=("frtc",))
    model = FRTCModel(name="m1")
    ws.save_model(model)
    p = tmp_path / "frtc" / "m1.frtc"
    assert p.is_file()

    loaded = ws.load_model("m1.frtc")
    assert is_successful(loaded)
    assert loaded.unwrap().name == "m1"


def test_save_and_load_spectrum_model(tmp_path):
    ws = make_workspace(tmp_path, extra=("spectrum",))
    model = SpectrumModel.construct_new("s1", "gauss")
    ws.save_model(model)
    p = tmp_path / "spectrum" / "s1.spm"
    assert p.is_file()

    loaded = ws.load_model("s1.spm")
    assert is_successful(loaded)
    assert loaded.unwrap().name == "s1"


def test_load_exp_model_returns_model(tmp_path):
    ws = make_workspace(tmp_path)
    (tmp_path / "exp" / "a.exp").write_text("! c\n", encoding="utf-8")
    model = ws.load_model("a.exp")
    assert isinstance(model, ExpModel)
    assert model.name == "a.exp"


def test_load_model_unsupported_extension_raises(tmp_path):
    ws = make_workspace(tmp_path)
    with pytest.raises(Exception):
        ws.load_model("x.txt")


# --- last_task ------------------------------------------------------------

def test_last_task_roundtrip(tmp_path):
    ws = make_workspace(tmp_path, extra=("races",))
    t = Task(exp="a.exp", equ="b.equ", title="smoke")
    ws.save_last_task(t)
    assert (tmp_path / "races" / "last_task").is_file()

    loaded = ws.get_last_task()
    assert loaded.exp == "a.exp"
    assert loaded.equ == "b.equ"
    assert loaded.title == "smoke"


def test_get_last_task_default_when_missing(tmp_path):
    ws = make_workspace(tmp_path, extra=("races",))
    t = ws.get_last_task()
    assert isinstance(t, Task)
    assert t.exp == ""


# --- README / help / spectrum ---------------------------------------------

def test_get_readme_default_and_present(tmp_path):
    ws = make_workspace(tmp_path)
    assert ws.get_ReadMe() == "No README file"
    (tmp_path / "README.md").write_text("# hi", encoding="utf-8")
    assert ws.get_ReadMe() == "# hi"


def test_get_help_path(tmp_path):
    ws = make_workspace(tmp_path)
    p = ws.get_help_path()
    assert p is not None
    assert Path(p).as_posix().endswith("doc/html/publish/index.html")


def test_load_spectrum_data_gauss(tmp_path):
    ws = make_workspace(tmp_path)
    model = SpectrumModel.construct_new("s1", "gauss")
    res = ws.load_spectrum_data(model)
    assert is_successful(res)
    data = res.unwrap()
    assert "Ntor" in data
    assert "Amp" in data


def test_get_spectrum_dat_file_path_absolute(tmp_path):
    ws = make_workspace(tmp_path)
    f = tmp_path / "s.dat"
    f.write_text("1 2\n", encoding="utf-8")
    res = ws.get_spectrum_dat_file_path(str(f))
    assert is_successful(res)
    assert res.unwrap() == f


def test_get_spectrum_dat_file_path_missing(tmp_path):
    ws = make_workspace(tmp_path)
    res = ws.get_spectrum_dat_file_path("nope.dat")
    assert not is_successful(res)


def test_workspace_path_result(tmp_path):
    ws = make_workspace(tmp_path)
    assert is_successful(ws.path)
    assert is_successful(ws.join_path("exp"))
