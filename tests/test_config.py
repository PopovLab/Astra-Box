"""Headless-тесты ``astra_box/config.py``: таймаут расчёта из config.json."""

from astra_box.appdata import config


def test_run_timeout_from_config(monkeypatch):
    monkeypatch.setattr(config, "get", lambda: {"Run": {"timeout": 120}})
    assert config.get_run_timeout() == 120


def test_run_timeout_default_when_missing(monkeypatch):
    monkeypatch.setattr(config, "get", lambda: {"Astra Profiles": {}})
    assert config.get_run_timeout() == config.DEFAULT_RUN_TIMEOUT == 600


def test_run_timeout_default_when_run_block_missing(monkeypatch):
    monkeypatch.setattr(config, "get", lambda: {"Run": None})
    assert config.get_run_timeout() == config.DEFAULT_RUN_TIMEOUT


def test_run_timeout_invalid_value_falls_back(monkeypatch):
    monkeypatch.setattr(config, "get", lambda: {"Run": {"timeout": "abc"}})
    assert config.get_run_timeout() == config.DEFAULT_RUN_TIMEOUT


def test_run_timeout_zero_disables_timeout(monkeypatch):
    monkeypatch.setattr(config, "get", lambda: {"Run": {"timeout": 0}})
    assert config.get_run_timeout() == 0
