# kernel.py
"""``Kernel`` — GUI-совместимый запуск расчёта ASTRA поверх ``astra_box/engine/job.py``.

Сохраняет контракт для ``astra_box/gui/pages/run_astra_page.py``: ``Kernel()``,
``kernel_id``, ``is_running``, ``message_queue``, ``start(work_space=...,
task=..., options=...)``, ``stop()``. Lifecycle и логи — в ``Job``,
оркестрация расчёта — в ``engine/astra_job.py`` (``AstraJob``).
"""

import time

from astra_box.run.task import Task
from astra_box.engine.astra_job import AstraJob
from astra_box.engine.job import Job
from astra_box.workspace.compat import WorkspaceAdapter


class Kernel(Job):
    """Тонкая обёртка над ``Job`` для запуска расчёта ASTRA."""

    @property
    def kernel_id(self) -> int:
        return self.job_id

    def start(self, work_space: WorkspaceAdapter, task: Task, options: str) -> None:
        """Запустить расчёт ASTRA в отдельном потоке."""
        job = AstraJob(self.log, self.log_file)
        super().start(job.run, work_space, task, options)

    def _run_test(self, steps: int, delay: float) -> None:
        """Демо-задача (TODO: шаг 4 — перенести в тесты)."""
        self.log.info("Вычисления начаты")
        for step in range(1, steps + 1):
            time.sleep(delay)
            progress = int(step / steps * 100)
            self.log.info(f"Шаг {step}/{steps} ({progress}%) завершён.")
        self.log.info("Вычисления успешно завершены")
