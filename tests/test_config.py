"""Headless-тесты ``astra_box/Config.py``: таймаут расчёта из config.json."""

from astra_box import Config


def test_run_timeout_from_config(monkeypatch):
    monkeypatch.setattr(Config, "get", lambda: {"Run": {"timeout": 120}})
    assert Config.get_run_timeout() == 120


def test_run_timeout_default_when_missing(monkeypatch):
    monkeypatch.setattr(Config, "get", lambda: {"Astra Profiles": {}})
    assert Config.get_run_timeout() == Config.DEFAULT_RUN_TIMEOUT == 600


def test_run_timeout_default_when_run_block_missing(monkeypatch):
    monkeypatch.setattr(Config, "get", lambda: {"Run": None})
    assert Config.get_run_timeout() == Config.DEFAULT_RUN_TIMEOUT


def test_run_timeout_invalid_value_falls_back(monkeypatch):
    monkeypatch.setattr(Config, "get", lambda: {"Run": {"timeout": "abc"}})
    assert Config.get_run_timeout() == Config.DEFAULT_RUN_TIMEOUT


def test_run_timeout_zero_disables_timeout(monkeypatch):
    monkeypatch.setattr(Config, "get", lambda: {"Run": {"timeout": 0}})
    assert Config.get_run_timeout() == 0
