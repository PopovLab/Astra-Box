"""Headless-тесты ``astra_box.appdata.paths``: пути не зависят от текущего каталога (cwd)."""

import json

from astra_box.appdata import config, history, paths


def test_repo_root_contains_pyproject():
    assert (paths.repo_root() / "pyproject.toml").is_file()


def test_data_dir_is_absolute_and_cwd_independent(monkeypatch, tmp_path):
    monkeypatch.delenv("ASTRA_BOX_DATA_DIR", raising=False)
    expected = paths.repo_root() / "data"

    monkeypatch.chdir(tmp_path)

    assert paths.data_dir() == expected
    assert paths.data_dir().is_absolute()


def test_data_dir_env_override(monkeypatch, tmp_path):
    target = tmp_path / "custom-data"
    monkeypatch.setenv("ASTRA_BOX_DATA_DIR", str(target))

    assert paths.data_dir() == target


def test_images_dir_is_repo_images(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)

    assert paths.images_dir() == paths.repo_root() / "Images"


def test_config_path_is_cwd_independent(monkeypatch, tmp_path):
    monkeypatch.delenv("ASTRA_BOX_DATA_DIR", raising=False)

    monkeypatch.chdir(tmp_path)

    assert config.get_config_path() == str(paths.repo_root() / "data" / "config.json")


def test_config_get_reads_data_dir(monkeypatch, tmp_path):
    target = tmp_path / "cfg"
    target.mkdir()
    (target / "config.json").write_text(
        json.dumps({"Astra Profiles": {"X": {"home": "/h", "profile": "p"}}, "Run": {"timeout": 7}}),
        encoding="utf-8",
    )
    monkeypatch.setenv("ASTRA_BOX_DATA_DIR", str(target))
    monkeypatch.setattr(config, "__instance", config.get())
    monkeypatch.chdir(tmp_path)

    assert config.get_astra_profile_list() == ["X"]
    assert config.get_run_timeout() == 7


def test_config_save_creates_data_dir(monkeypatch, tmp_path):
    target = tmp_path / "nested" / "data"
    monkeypatch.setenv("ASTRA_BOX_DATA_DIR", str(target))

    config.save()

    saved = target / "config.json"
    assert saved.is_file()
    assert "Astra Profiles" in json.loads(saved.read_text(encoding="utf-8"))


def test_history_creates_data_dir_and_is_cwd_independent(monkeypatch, tmp_path):
    target = tmp_path / "nested" / "data"
    monkeypatch.setenv("ASTRA_BOX_DATA_DIR", str(target))
    monkeypatch.chdir(tmp_path)

    assert history.history_exist() is False
    assert history.get_list() == []

    history.add_new("D:/ws/one")

    assert history.history_exist() is True
    assert history.get_last() == "D:/ws/one"
    assert (target / "history.json").is_file()
