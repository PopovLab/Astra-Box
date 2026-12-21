# kernel.py
import time
import threading
from queue import Queue
from loguru import logger

from AstraBox.Task import Task
from astra_box.workspace_compat import WorkspaceAdapter
from core.astra_job import AstraJob

class Kernel:
    """Каждое ядро имеет свой логгер, очередь сообщений и файловый лог."""

    _next_id = 1
    _lock = threading.Lock()

    def __init__(self):
        with Kernel._lock:
            self.kernel_id = Kernel._next_id
            Kernel._next_id += 1

        self.message_queue = Queue()
        self.is_running = False
        self._thread = None
        self._stop_flag = threading.Event()
        # Создаём локальный логгер с привязкой к kernel_id
        self.log = logger.bind(kernel_id=self.kernel_id)
        self.log_file = f"logs/kernel_{self.kernel_id}.log"
        # id глобальных обработчиков loguru, добавленных этим ядром
        self._handler_ids: list[int] = []

    def _own(self, record) -> bool:
        """Фильтр loguru: только сообщения этого ядра."""
        return record["extra"].get("kernel_id") == self.kernel_id

    def _setup_handlers(self):
        """Добавляем обработчики loguru для этого ядра (файл + очередь)."""
        # 1. Файловый обработчик (пишет в kernel_X.log)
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
            colorize=False
        ))

    def close(self) -> None:
        """Снять обработчики loguru этого ядра (идемпотентно)."""
        for handler_id in self._handler_ids:
            try:
                logger.remove(handler_id)
            except ValueError:
                pass  # обработчик уже снят
        self._handler_ids = []

    def _queue_sink(self, message):
        """Функция-приёмник: кладёт сообщение в очередь."""
        self.message_queue.put(message)

    def start(self, **kwargs) -> None:
        if self.is_running:
            raise RuntimeError(f"Kernel {self.kernel_id} уже выполняет вычисления")

        self.is_running = True
        self._stop_flag.clear()
        # Обработчики логов живут только на время запуска (см. _run/finally)
        self._setup_handlers()
        self._thread = threading.Thread(
            target=self._run,
            kwargs= kwargs,
            daemon=True
        )
        self._thread.start()

    def stop(self) -> None:
        """Останавливает выполнение вычислений, если они запущены."""
        if not self.is_running:
            return
        self._stop_flag.set()
        self.log.info("Получен сигнал остановки вычислений")
        # Ждём завершения потока с таймаутом (опционально)
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=2.0)
            if self._thread.is_alive():
                self.log.warning("Поток вычислений не завершился вовремя")
        self.is_running = False       
        self.message_queue.put("__DONE__\n")  # маркер завершения 

    def _run(self, **kwargs) -> None:
        try:
            match kwargs:
                case {"steps": int(s), "delay": float(d)}:
                    self.log.info(f"Цикл на {s} шагов с паузой {d} сек.")
                    self._run_test(s, d)

                case {"work_space": WorkspaceAdapter() as w, "task": Task() as t, "options": str(o)}:
                    self._run_astra(w, t, o)

                case _:
                    print("Неизвестная конфигурация параметров")
                    print(kwargs)
                    self.log.error("Неизвестная конфигурация параметров")
        except Exception as e:
            self.log.exception("Ошибка в потоке вычислений")
        finally:
            self.is_running = False
            self.message_queue.put("__DONE__\n")  # маркер завершения
            self.close()
                

    def _run_test(self, steps: int, delay: float) -> None:
        self.log.info("Вычисления начаты")
        for step in range(1, steps + 1):
            time.sleep(delay)
            progress = int(step / steps * 100)
            self.log.info(f"Шаг {step}/{steps} ({progress}%) завершён.")
        self.log.info("Вычисления успешно завершены")


    def _run_astra(self, work_space: WorkspaceAdapter, task: Task, options: str) -> None:
        """Оркестрация вынесена в ``core/astra_job.py: AstraJob``."""
        AstraJob(self.log, self.log_file).run(work_space, task, options)
