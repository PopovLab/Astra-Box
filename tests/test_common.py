"""Фаза 1: тесты нового пакета ``astra_box.common``.

Headless: не требуют дисплея, WSL и ASTRA. Проверяют таймаут-проверки ФС
(``fsprobe``) и что обнаружение WSL (``wsl_discovery``) не падает и возвращает
ожидаемые типы. ``shell`` не тестируется — открывает внешние программы.
"""

import time

from astra_box.common import fsprobe, shell, wsl_discovery


# --- fsprobe: is_dir / is_file -------------------------------------------

def test_is_dir_true(tmp_path):
    assert fsprobe.is_dir(tmp_path) is True


def test_is_dir_missing(tmp_path):
    assert fsprobe.is_dir(tmp_path / "nope") is False


def test_is_dir_on_file(tmp_path):
    f = tmp_path / "a.txt"
    f.write_text("x", encoding="utf-8")
    assert fsprobe.is_dir(f) is False


def test_is_file_true(tmp_path):
    f = tmp_path / "a.txt"
    f.write_text("x", encoding="utf-8")
    assert fsprobe.is_file(f) is True


def test_is_file_on_dir(tmp_path):
    assert fsprobe.is_file(tmp_path) is False


# --- fsprobe: available_dirs ---------------------------------------------

def test_available_dirs_filters_and_keeps_order(tmp_path):
    a = tmp_path / "a"
    b = tmp_path / "b"
    a.mkdir()
    b.mkdir()
    missing = tmp_path / "missing"
    assert fsprobe.available_dirs([b, missing, a]) == [b, a]


def test_available_dirs_empty():
    assert fsprobe.available_dirs([]) == []


# --- fsprobe: таймаут -----------------------------------------------------

def test_probe_respects_timeout(tmp_path):
    def slow(_path):
        time.sleep(0.3)
        return True

    assert fsprobe._probe(slow, tmp_path, 0.01) is False


def test_probe_success(tmp_path):
    assert fsprobe._probe(lambda _path: True, tmp_path, 1.0) is True


# --- shell ----------------------------------------------------------------

def test_shell_exports_callables():
    assert callable(shell.open_folder)
    assert callable(shell.open_in_default_app)


# --- wsl_discovery ---------------------------------------------------------

def test_wsl_distros_is_list():
    assert isinstance(wsl_discovery.wsl_distros(), list)


def test_wsl_roots_is_list_of_pairs():
    roots = wsl_discovery.wsl_roots()
    assert isinstance(roots, list)
    for distro, path in roots:
        assert isinstance(distro, str) and distro
        assert isinstance(path, str) and path
