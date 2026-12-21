"""Headless-тесты ``core/kernel.py``: жизненный цикл обработчиков loguru (P1).

Проверяем, что глобальные обработчики loguru, добавляемые ядром, снимаются
после запуска, не текут между запусками и логи ядер не пересекаются.
"""

import queue

from loguru import logger

from core.kernel import Kernel


def handler_count() -> int:
    return len(logger._core.handlers)


def drain(q: queue.Queue) -> list[str]:
    items = []
    while True:
        try:
            items.append(q.get_nowait())
        except queue.Empty:
            return items


def test_init_does_not_add_handlers(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    before = handler_count()

    kernel = Kernel()
    try:
        assert handler_count() == before
        assert kernel._handler_ids == []
    finally:
        kernel.close()


def test_handlers_removed_after_run(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    before = handler_count()
    kernel = Kernel()

    kernel.start(steps=1, delay=0.0)
    kernel._thread.join(timeout=5)

    assert not kernel._thread.is_alive()
    assert handler_count() == before
    assert kernel._handler_ids == []

    messages = drain(kernel.message_queue)
    assert any("Шаг 1/1" in m for m in messages)
    assert messages[-1] == "__DONE__\n"


def test_logs_not_crossed_between_kernels(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    before = handler_count()
    k1 = Kernel()
    k1._setup_handlers()
    k2 = Kernel()
    k2._setup_handlers()
    try:
        k1.log.info("only-k1")
        k2.log.info("only-k2")
    finally:
        k1.close()
        k2.close()

    assert handler_count() == before
    log1 = (tmp_path / "logs" / f"kernel_{k1.kernel_id}.log").read_text(encoding="utf-8")
    log2 = (tmp_path / "logs" / f"kernel_{k2.kernel_id}.log").read_text(encoding="utf-8")
    assert "only-k1" in log1 and "only-k2" not in log1
    assert "only-k2" in log2 and "only-k1" not in log2


def test_sequential_kernels_do_not_leak_handlers(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    before = handler_count()

    for _ in range(3):
        kernel = Kernel()
        kernel._setup_handlers()
        kernel.log.info(f"msg-{kernel.kernel_id}")
        kernel.close()

    assert handler_count() == before


def test_queue_sink_receives_only_own_messages(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    k1 = Kernel()
    k1._setup_handlers()
    k2 = Kernel()
    k2._setup_handlers()
    try:
        k1.log.info("to-k1")
        k2.log.info("to-k2")
    finally:
        k1.close()
        k2.close()

    msgs1 = drain(k1.message_queue)
    msgs2 = drain(k2.message_queue)
    assert any("to-k1" in m for m in msgs1)
    assert not any("to-k2" in m for m in msgs1)
    assert any("to-k2" in m for m in msgs2)
    assert not any("to-k1" in m for m in msgs2)


def test_close_is_idempotent(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    before = handler_count()
    kernel = Kernel()
    kernel._setup_handlers()
    kernel.close()
    kernel.close()  # повторный вызов не должен падать
    assert handler_count() == before
