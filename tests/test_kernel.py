"""Headless-тесты ``astra_box/engine/kernel.py``: Kernel как обёртка над Job (шаг 2).

Проверяем GUI-контракт: сигнатуры вызовов, ``kernel_id``, ``is_running``,
``message_queue`` и делегирование в ``AstraJob`` (без WSL и ASTRA).
"""

import threading

import pytest
from loguru import logger

from astra_box.run.task import Task
from astra_box.engine.kernel import Kernel


def handler_count() -> int:
    return len(logger._core.handlers)


def make_stub_astra_job(monkeypatch, calls, status=0, release=None):
    class StubAstraJob:
        def __init__(self, log, log_file):
            calls.append(("init", log_file))

        def run(self, work_space, task, options):
            calls.append(("run", work_space, task, options))
            if release is not None:
                release.wait(timeout=5)
            return status

    monkeypatch.setattr("astra_box.engine.kernel.AstraJob", StubAstraJob)


def test_kernel_id_maps_to_job_id():
    kernel = Kernel()
    try:
        assert kernel.kernel_id == kernel.job_id
    finally:
        kernel.close()


def test_start_delegates_to_astra_job(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    before = handler_count()
    calls = []
    make_stub_astra_job(monkeypatch, calls, status=124)
    kernel = Kernel()
    workspace = object()
    task = Task(exp="e.exp")

    kernel.start(workspace, task, "no_pause")
    kernel._thread.join(timeout=5)

    assert calls == [("init", kernel.log_file), ("run", workspace, task, "no_pause")]
    assert kernel.result == 124
    assert kernel.is_running is False
    assert handler_count() == before
    assert kernel.message_queue.get_nowait() == "__DONE__\n"


def test_start_accepts_keyword_arguments(monkeypatch, tmp_path):
    """RunAstraPage вызывает: kernel.start(work_space=..., task=..., options=...)."""
    monkeypatch.chdir(tmp_path)
    calls = []
    make_stub_astra_job(monkeypatch, calls)
    kernel = Kernel()
    workspace = object()
    task = Task(exp="e.exp")

    kernel.start(work_space=workspace, task=task, options="no_pause")
    kernel._thread.join(timeout=5)

    assert calls[-1] == ("run", workspace, task, "no_pause")


def test_double_start_raises_with_kernel_id(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    calls = []
    release = threading.Event()
    make_stub_astra_job(monkeypatch, calls, release=release)
    kernel = Kernel()
    task = Task(exp="e.exp")
    kernel.start(object(), task, "no_pause")
    try:
        with pytest.raises(RuntimeError, match=str(kernel.kernel_id)):
            kernel.start(object(), task, "no_pause")
    finally:
        release.set()
        kernel._thread.join(timeout=5)
