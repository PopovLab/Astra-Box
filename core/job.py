# job.py
"""Универсальный исполнитель задачи в отдельном потоке.

``Job`` владеет потоком, признаком отмены, очередью сообщений для GUI и
глобальными обработчиками loguru (файл + очередь). Ничего не знает про
ASTRA/Config/WSL/Task: задача — любой callable, передаваемый в ``start()``.

Выделено из ``core/kernel.py`` (шаг 2, ``TODO/core-kernel-refactor.md``).
"""

import threading
from queue import Queue

from loguru import logger


class Job:
    """Поток + отмена + очередь сообщений + управление обработчиками loguru."""

    _next_id = 1
    _lock = threading.Lock()

    def __init__(self) -> None:
        with Job._lock:
            self.job_id = Job._next_id
            Job._next_id += 1

        self.message_queue = Queue()
        self.is_running = False
        self.result = None
        self._thread = None
        self._stop_flag = threading.Event()
        self._target = None
        self._args: tuple = ()
        self._kwargs: dict = {}

        # Локальный логгер с привязкой к job_id (обработчики — в start())
        self.log = logger.bind(job_id=self.job_id)
        self.log_file = f"logs/kernel_{self.job_id}.log"
        # id глобальных обработчиков loguru, добавленных этим job'ом
        self._handler_ids: list[int] = []

    # --- логи ---

    def _own(self, record) -> bool:
        """Фильтр loguru: только сообщения этого job'а."""
        return record["extra"].get("job_id") == self.job_id

    def _setup_handlers(self) -> None:
        """Добавляем обработчики loguru (файл + очередь GUI)."""
        # 1. Файловый обработчик (пишет в logs/kernel_X.log)
        self._handler_ids.append(self.log.add(
            self.log_file,
            encoding="utf-8",
            level="INFO",
            format="{time:YYYY-MM-DD HH:mm:ss} | {level} | {message}",
            colorize=False,
            mode="w",
            filter=self._own,
        ))

        # 2. Обработчик для отправки сообщений в очередь GUI
        self._handler_ids.append(self.log.add(
            self._queue_sink,
            level="INFO",
            format="{time:YYYY-MM-DD HH:mm:ss} | {level} | <level>{message}</level>",
            filter=self._own,
            colorize=False,
        ))

    def _queue_sink(self, message) -> None:
        """Функция-приёмник: кладёт сообщение в очередь."""
        self.message_queue.put(message)

    def close(self) -> None:
        """Снять обработчики loguru этого job'а (идемпотентно)."""
        for handler_id in self._handler_ids:
            try:
                logger.remove(handler_id)
            except ValueError:
                pass  # обработчик уже снят
        self._handler_ids = []

    # --- lifecycle ---

    def start(self, target, *args, **kwargs) -> None:
        """Запустить ``target(*args, **kwargs)`` в отдельном потоке."""
        if self.is_running:
            raise RuntimeError(f"Job {self.job_id} уже выполняет вычисления")

        self._target = target
        self._args = args
        self._kwargs = kwargs
        self.result = None
        self.is_running = True
        self._stop_flag.clear()
        # Обработчики логов живут только на время запуска (см. _run/finally)
        self._setup_handlers()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        """Остановить выполнение, если оно запущено."""
        if not self.is_running:
            return
        self._stop_flag.set()
        self.log.info("Получен сигнал остановки вычислений")
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=2.0)
            if self._thread.is_alive():
                self.log.warning("Поток вычислений не завершился вовремя")
        self.is_running = False
        self.message_queue.put("__DONE__\n")  # маркер завершения

    def is_cancelled(self) -> bool:
        """Был ли запрошен останов (задача проверяет между этапами)."""
        return self._stop_flag.is_set()

    def _run(self) -> None:
        try:
            self.result = self._target(*self._args, **self._kwargs)
        except Exception:
            self.log.exception("Ошибка в потоке вычислений")
        finally:
            self.is_running = False
            self.message_queue.put("__DONE__\n")  # маркер завершения
            self.close()
