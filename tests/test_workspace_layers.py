"""Фаза 3B: headless-тесты ``astra_box.workspace_layers``.

Проверяют, что каждый слой читает/пишет свою модель, диспетчеризацию фасада и
служебные операции. Не требуют дисплея, WSL и ASTRA.
"""

from pathlib import Path

import pytest
from returns.pipeline import is_successful

from AstraBox.Models.ExpModel import ExpModel
from AstraBox.Models.FRTCModel import FRTCModel
from AstraBox.Models.RTModel import RTModel
from AstraBox.Models.SpectrumModel_v2 import SpectrumModel
from AstraBox.Task import Task
from astra_box.navigator import LayerNavigator, RacesNavigator
from astra_box.workspace_layers import (
    ExpLayer,
    FrtcLayer,
    RacesLayer,
    SpectrumLayer,
    WorkspaceNavigator,
)


def make_nav(tmp_path: Path) -> WorkspaceNavigator:
    nav = WorkspaceNavigator(tmp_path)
    nav.ensure()
    return nav


# --- классы слоёв ---------------------------------------------------------

def test_layer_classes_and_ext():
    assert issubclass(ExpLayer, LayerNavigator)
    assert issubclass(RacesLayer, RacesNavigator)
    assert ExpLayer.KIND == "ExpModel"
    assert ExpLayer.EXT == (".exp",)
    assert FrtcLayer.EXT == (".frtc",)
    assert SpectrumLayer.EXT == (".spm",)
    assert RacesLayer.EXT == (".zip",)


def test_facade_constructs_typed_layers(tmp_path):
    nav = WorkspaceNavigator(tmp_path)
    assert isinstance(nav.exp, ExpLayer)
    assert isinstance(nav.frtc, FrtcLayer)
    assert isinstance(nav.spectrum, SpectrumLayer)
    assert isinstance(nav.races, RacesLayer)


# --- текстовые модели -----------------------------------------------------

def test_load_text_model(tmp_path):
    nav = make_nav(tmp_path)
    (tmp_path / "exp" / "hello.exp").write_text("EXP DATA", encoding="utf-8")
    model = nav.exp.load("hello.exp")
    assert isinstance(model, ExpModel)
    assert model.text == "EXP DATA"
    assert model.name == "hello.exp"


def test_save_text_model(tmp_path):
    nav = make_nav(tmp_path)
    model = ExpModel("world", "W")
    saved = nav.exp.save(model)
    assert saved == tmp_path / "exp" / "world.exp"
    assert saved.read_text(encoding="utf-8") == "W"


def test_save_text_model_name_override(tmp_path):
    nav = make_nav(tmp_path)
    model = ExpModel("old", "W")
    saved = nav.exp.save(model, name="new")
    assert saved == tmp_path / "exp" / "new.exp"
    assert not (tmp_path / "exp" / "old.exp").exists()


# --- json-модели (pydantic) ----------------------------------------------

def test_frtc_create_save_load(tmp_path):
    nav = make_nav(tmp_path)
    model = nav.create("FRTCModel")
    assert isinstance(model, FRTCModel)
    saved = nav.save(model)
    assert saved == tmp_path / "frtc" / f"{model.name}.frtc"
    res = nav.frtc.load(saved)
    assert is_successful(res)
    assert res.unwrap().name == model.name


def test_spectrum_create_save_load(tmp_path):
    nav = make_nav(tmp_path)
    model = nav.create("SpectrumModel", "gauss")
    assert isinstance(model, SpectrumModel)
    saved = nav.save(model)
    assert saved == tmp_path / "spectrum" / f"{model.name}.spm"
    res = nav.spectrum.load(saved)
    assert is_successful(res)
    assert res.unwrap().name == model.name


# --- RTModel (json через save_to_json) -----------------------------------

def test_rt_save_load(tmp_path):
    nav = make_nav(tmp_path)
    nav.rt.ensure()
    model = RTModel(name="rt_test")
    saved = nav.rt.save(model)
    assert saved == tmp_path / "ray_tracing" / "rt_test.rt"
    loaded = nav.rt.load(saved)
    assert isinstance(loaded, RTModel)
    assert loaded.name == "rt_test"


# --- диспетчеризация ------------------------------------------------------

def test_layer_for_and_ext(tmp_path):
    nav = WorkspaceNavigator(tmp_path)
    assert nav.layer_for("ExpModel") is nav.exp
    assert nav.layer_for("FRTCModel") is nav.frtc
    assert nav.layer_for("RaceModel") is nav.races
    assert nav.layer_for("Nope") is None
    assert nav.layer_for_ext(".exp") is nav.exp
    assert nav.layer_for_ext(".zip") is nav.races
    assert nav.layer_for_ext(".nope") is None


def test_facade_load_dispatch(tmp_path):
    nav = make_nav(tmp_path)
    (tmp_path / "exp" / "x.exp").write_text("data", encoding="utf-8")
    model = nav.load("x.exp")
    assert isinstance(model, ExpModel)


def test_facade_load_unknown_ext(tmp_path):
    nav = make_nav(tmp_path)
    with pytest.raises(Exception):
        nav.load("x.unknown")


# --- last_task ------------------------------------------------------------

def test_last_task_round_trip(tmp_path):
    nav = make_nav(tmp_path)
    nav.races.save_last_task(Task(exp="e.exp", equ="q.equ"))
    loaded = nav.races.load_last_task()
    assert loaded.exp == "e.exp"
    assert loaded.equ == "q.equ"


def test_last_task_default(tmp_path):
    nav = make_nav(tmp_path)
    assert isinstance(nav.races.load_last_task(), Task)


# --- служебное ------------------------------------------------------------

def test_read_readme(tmp_path):
    nav = make_nav(tmp_path)
    assert nav.read_readme() == "No README file"
    nav.readme_path().write_text("hello", encoding="utf-8")
    assert nav.read_readme() == "hello"


def test_spectrum_data_path(tmp_path):
    nav = make_nav(tmp_path)
    nav.spectrum_data_dir().mkdir()
    (nav.spectrum_data_dir() / "s.dat").write_text("1 2", encoding="utf-8")

    assert is_successful(nav.spectrum_data_path("s.dat"))
    assert nav.spectrum_data_path("s.dat").unwrap() == nav.spectrum_data_dir() / "s.dat"
    assert not is_successful(nav.spectrum_data_path("missing.dat"))
    assert not is_successful(nav.spectrum_data_path(tmp_path / "abs_missing.dat"))

    abs_file = tmp_path / "abs.dat"
    abs_file.write_text("x", encoding="utf-8")
    assert is_successful(nav.spectrum_data_path(abs_file))


def test_load_spectrum_data_gauss(tmp_path):
    nav = make_nav(tmp_path)
    model = nav.create("SpectrumModel", "gauss")
    res = nav.load_spectrum_data(model)
    assert is_successful(res)
    assert "Amp" in res.unwrap()
