"""Headless-тесты ``astra_box/engine/job.py``: Job — поток, очередь, отмена, логи.

Без GUI, WSL и ASTRA: задачи — обычные функции.
"""

import queue
import threading
import time

import pytest
from loguru import logger

from astra_box.engine.job import Job


def handler_count() -> int:
    return len(logger._core.handlers)


def drain(q: queue.Queue) -> list[str]:
    items = []
    while True:
        try:
            items.append(q.get_nowait())
        except queue.Empty:
            return items


def start_and_wait(job: Job, target, *args, **kwargs) -> Job:
    job.start(target, *args, **kwargs)
    job._thread.join(timeout=5)
    assert not job._thread.is_alive()
    return job


def test_init_does_not_add_handlers():
    before = handler_count()
    job = Job()
    try:
        assert handler_count() == before
        assert job._handler_ids == []
    finally:
        job.close()


def test_run_executes_target_and_stores_result(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    before = handler_count()
    seen = []

    def target(a, b, c=0):
        seen.append((a, b, c))
        return a + b + c

    job = start_and_wait(Job(), target, 2, 3, c=4)

    assert seen == [(2, 3, 4)]
    assert job.result == 9
    assert job.is_running is False
    assert handler_count() == before
    assert job.message_queue.get_nowait() == "__DONE__\n"


def test_target_log_is_written_to_file_and_queue(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    before = handler_count()

    def target(log):
        log.info("hello-from-job")

    job = Job()
    job.start(target, job.log)
    job._thread.join(timeout=5)

    assert handler_count() == before
    log_text = (tmp_path / "logs" / f"kernel_{job.job_id}.log").read_text(encoding="utf-8")
    assert "hello-from-job" in log_text
    messages = drain(job.message_queue)
    assert any("hello-from-job" in m for m in messages)
    assert messages[-1] == "__DONE__\n"


def test_exception_in_target_closes_handlers(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    before = handler_count()

    def target():
        raise ValueError("boom")

    job = start_and_wait(Job(), target)

    assert job.result is None
    assert job.is_running is False
    assert handler_count() == before
    assert any("Ошибка в потоке вычислений" in m for m in drain(job.message_queue))


def test_logs_not_crossed_between_jobs(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    before = handler_count()
    j1 = Job()
    j1._setup_handlers()
    j2 = Job()
    j2._setup_handlers()
    try:
        j1.log.info("only-j1")
        j2.log.info("only-j2")
    finally:
        j1.close()
        j2.close()

    assert handler_count() == before
    log1 = (tmp_path / "logs" / f"kernel_{j1.job_id}.log").read_text(encoding="utf-8")
    log2 = (tmp_path / "logs" / f"kernel_{j2.job_id}.log").read_text(encoding="utf-8")
    assert "only-j1" in log1 and "only-j2" not in log1
    assert "only-j2" in log2 and "only-j1" not in log2


def test_sequential_jobs_do_not_leak_handlers(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    before = handler_count()

    for _ in range(3):
        job = start_and_wait(Job(), lambda: None)
        assert job._handler_ids == []

    assert handler_count() == before


def test_queue_sink_receives_only_own_messages(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    j1 = Job()
    j1._setup_handlers()
    j2 = Job()
    j2._setup_handlers()
    try:
        j1.log.info("to-j1")
        j2.log.info("to-j2")
    finally:
        j1.close()
        j2.close()

    msgs1 = drain(j1.message_queue)
    msgs2 = drain(j2.message_queue)
    assert any("to-j1" in m for m in msgs1)
    assert not any("to-j2" in m for m in msgs1)
    assert any("to-j2" in m for m in msgs2)
    assert not any("to-j1" in m for m in msgs2)


def test_close_is_idempotent(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    before = handler_count()
    job = Job()
    job._setup_handlers()
    job.close()
    job.close()
    assert handler_count() == before


def test_double_start_raises(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    release = threading.Event()

    def target():
        release.wait(timeout=5)

    job = Job()
    job.start(target)
    try:
        with pytest.raises(RuntimeError):
            job.start(target)
    finally:
        release.set()
        job._thread.join(timeout=5)

    assert job.is_running is False
    assert handler_count() == len(logger._core.handlers)


def test_stop_sets_cancel_flag(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    started = threading.Event()
    release = threading.Event()

    def target():
        started.set()
        release.wait(timeout=5)

    job = Job()
    job.start(target)
    assert started.wait(timeout=5)
    assert job.is_cancelled() is False

    job._stop_flag.set()
    assert job.is_cancelled() is True

    release.set()
    job._thread.join(timeout=5)


def test_running_flag_is_true_during_run(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    started = threading.Event()
    release = threading.Event()

    def target():
        started.set()
        release.wait(timeout=5)
        return time.time()

    job = Job()
    job.start(target)
    assert started.wait(timeout=5)
    assert job.is_running is True
    release.set()
    job._thread.join(timeout=5)
    assert job.is_running is False
    assert job.result is not None
