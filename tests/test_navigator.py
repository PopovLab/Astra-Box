"""Фаза 2: headless-тесты ``astra_box.navigator``.

Не требуют дисплея, WSL и ASTRA. Проверяют дискавер файлов слоёв, фильтр по
расширениям, сортировку, служебные пути и ``ensure()`` фасада.
"""

from pathlib import Path

from astra_box.navigator import LayerNavigator, Navigator, RacesNavigator
from astra_box.workspace_layers import WorkspaceNavigator


def _touch(path: Path, text: str = "x") -> Path:
    path.write_text(text, encoding="utf-8")
    return path


# --- Navigator ------------------------------------------------------------

def test_path_joins_and_empty_returns_root(tmp_path):
    nav = Navigator(tmp_path)
    assert nav.path() == tmp_path
    assert nav.path("a", "b") == tmp_path / "a" / "b"


# --- LayerNavigator: items ------------------------------------------------

def test_items_filters_by_ext_and_sorts(tmp_path):
    _touch(tmp_path / "b.exp")
    _touch(tmp_path / "a.exp")
    _touch(tmp_path / "notes.txt")  # чужое расширение
    (tmp_path / "sub.exp").mkdir()  # папка, а не файл
    nav = LayerNavigator(tmp_path, ext=(".exp",))
    assert nav.names() == ["a.exp", "b.exp"]


def test_items_reverse(tmp_path):
    _touch(tmp_path / "a.exp")
    _touch(tmp_path / "b.exp")
    _touch(tmp_path / "c.exp")
    nav = LayerNavigator(tmp_path, ext=(".exp",))
    assert nav.names(reverse=True) == ["c.exp", "b.exp", "a.exp"]


def test_items_multi_ext(tmp_path):
    _touch(tmp_path / "a.f")
    _touch(tmp_path / "b.f90")
    _touch(tmp_path / "c.txt")
    nav = LayerNavigator(tmp_path, ext=(".f", ".f90"))
    assert nav.names() == ["a.f", "b.f90"]


def test_items_ignores_gitignore(tmp_path):
    _touch(tmp_path / ".gitignore")
    _touch(tmp_path / "a.exp")
    nav = LayerNavigator(tmp_path, ext=(".exp",))
    assert nav.names() == ["a.exp"]


def test_items_missing_dir(tmp_path):
    nav = LayerNavigator(tmp_path / "nope", ext=(".exp",))
    assert nav.items() == []
    assert nav.exists() is False


def test_items_no_ext_accepts_all_files(tmp_path):
    _touch(tmp_path / "a.txt")
    _touch(tmp_path / "b")
    nav = LayerNavigator(tmp_path)
    assert nav.names() == ["a.txt", "b"]


# --- LayerNavigator: ensure / names / find --------------------------------

def test_ensure_creates_dir(tmp_path):
    nav = LayerNavigator(tmp_path / "sub")
    assert nav.exists() is False
    assert nav.ensure() == tmp_path / "sub"
    assert nav.exists() is True


def test_names_and_find(tmp_path):
    _touch(tmp_path / "a.exp")
    _touch(tmp_path / "b.exp")
    nav = LayerNavigator(tmp_path, ext=(".exp",))
    assert nav.names() == ["a.exp", "b.exp"]
    assert nav.find("b.exp") == tmp_path / "b.exp"
    assert nav.find("zzz.exp") is None


# --- RacesNavigator -------------------------------------------------------

def test_races_ext_and_last_task(tmp_path):
    nav = RacesNavigator(tmp_path)
    assert nav.EXT == (".zip",)
    assert nav.REQUIRED is True
    assert nav.last_task_path() == tmp_path / "last_task"


def test_races_items_only_zip_and_reverse(tmp_path):
    _touch(tmp_path / "2024.zip")
    _touch(tmp_path / "2025.zip")
    _touch(tmp_path / "last_task")  # метаданные, не результат
    nav = RacesNavigator(tmp_path)
    assert nav.names() == ["2024.zip", "2025.zip"]
    assert nav.names(reverse=True) == ["2025.zip", "2024.zip"]


# --- WorkspaceNavigator ---------------------------------------------------

def test_facade_layer_subdirs(tmp_path):
    nav = WorkspaceNavigator(tmp_path)
    assert nav.root == tmp_path
    assert nav.exp.root == tmp_path / "exp"
    assert nav.equ.root == tmp_path / "equ"
    assert nav.sbr.root == tmp_path / "sbr"
    assert nav.rt.root == tmp_path / "ray_tracing"
    assert nav.frtc.root == tmp_path / "frtc"
    assert nav.spectrum.root == tmp_path / "spectrum"
    assert nav.races.root == tmp_path / "races"


def test_facade_layers_order(tmp_path):
    nav = WorkspaceNavigator(tmp_path)
    assert nav.layers() == [
        nav.exp, nav.equ, nav.sbr, nav.rt, nav.frtc, nav.spectrum, nav.races,
    ]


def test_ensure_only_required(tmp_path):
    WorkspaceNavigator(tmp_path).ensure()
    assert (tmp_path / "exp").is_dir()
    assert (tmp_path / "equ").is_dir()
    assert (tmp_path / "sbr").is_dir()
    assert (tmp_path / "races").is_dir()
    assert not (tmp_path / "ray_tracing").exists()
    assert not (tmp_path / "frtc").exists()
    assert not (tmp_path / "spectrum").exists()


def test_is_workspace(tmp_path):
    assert WorkspaceNavigator(tmp_path).is_workspace() is True
    assert WorkspaceNavigator(tmp_path / "nope").is_workspace() is False


def test_service_paths(tmp_path):
    nav = WorkspaceNavigator(tmp_path)
    assert nav.tmp("run") == tmp_path / "tmp" / "run"
    assert nav.spectrum_data_dir() == tmp_path / "spectrum_data"
    assert nav.doc_dir() == tmp_path / "doc"
    assert nav.help_path() == tmp_path / "doc" / "html" / "publish" / "index.html"
    assert nav.readme_path() == tmp_path / "README.md"
