# astra_job.py
"""Оркестрация расчёта ASTRA без привязки к GUI/потокам.

Вынесено из ``Kernel._run_astra`` (шаг 1 рефакторинга,
``TODO/core-kernel-refactor.md``). ``AstraJob`` не знает про Tk и потоки:
получает логгер (и путь к файловому логу) и выполняет расчёт синхронно.
"""

import zipfile

from loguru import logger
from returns.pipeline import is_successful

from astra_box import astra
from astra_box.appdata import config
from astra_box.run import race_zip
from astra_box.run.task import Task, TaskList
from astra_box.engine.runners import wsl
from astra_box.workspace.compat import WorkspaceAdapter


# код возврата GNU timeout при срабатывании таймаута
TIMEOUT_RC = 124


class AstraJob:
    """Профиль ASTRA → RaceZip → WSL → упаковка и выгрузка результатов."""

    def __init__(self, log=None, log_file: str | None = None,
                 headless: bool = False, timeout_s: int | None = None) -> None:
        self.log = log if log is not None else logger
        self.log_file = log_file
        # headless=True: запуск через WSLRunner.run_headless (без окна WSL,
        # стриминг вывода в лог, явное ожидание, опциональный таймаут)
        self.headless = headless
        self.timeout_s = timeout_s

    def run(self, work_space: WorkspaceAdapter, task: Task, options: str) -> int:
        """Выполнить расчёт.

        Возвращает статус: 0 — успех; 124 — таймаут (архив с частичными
        результатами всё равно собран); 1 — инфраструктурный сбой (нет профиля
        ASTRA, ошибка RaceZip); иное — код возврата скрипта запуска.
        """
        self.log.info("try start ASTRA")
        runner = wsl.create_runner(self.log)

        astra_profile = config.get_astra_profile(task.astra_profile)
        self.log.info(f'astra profile: {astra_profile}')
        if not runner.check_astra_profile(astra_profile):
            self.log.error('ASTRA is not available')
            return 1
        astra_user = astra_profile["profile"]
        astra_home = astra_profile["home"]

        wsl_path = f'{astra_home}/{astra_user}'
        self.log.info(f'start task {task.name}')

        runner.clear_work_folders(astra_home, astra_user)

        res = race_zip.create_race_zip(work_space, task)
        if is_successful(res):
            zip_file = res.unwrap()
            runner.put_file(zip_file, wsl_path)
            runner.exec(wsl_path, f'unzip -o {astra.RACE_ZIP}')

            task_list = None
            return_code = 0

            if task.exp == '*.*':
                # мультизапуск отложен (см. TODO/done/headless-run-cli.md)
                task_list = TaskList(main_task=task)
            else:
                # явный bash: у run_astra.sh нет shebang, и при запуске через
                # glibc execvp (например, под timeout) он попал бы в /bin/sh (dash),
                # где нет source и не подхватывается окружение oneAPI/ifort
                astra_cmd = f'bash ./{astra.RUN_SCRIPT} {astra_user} {task.exp} {task.equ} {options}'
                self.log.info(f'run: {astra_cmd}')
                if self.headless:
                    return_code = runner.run_headless(
                        astra_home, astra_cmd, timeout_s=self.timeout_s
                    )
                    if return_code == TIMEOUT_RC:
                        self.log.warning(
                            f'таймаут расчёта ({self.timeout_s} с) — '
                            'упакованы частичные результаты'
                        )
                    elif return_code != 0:
                        self.log.warning(
                            f'{astra.RUN_SCRIPT} завершился с кодом {return_code}'
                        )
                else:
                    runner.start_exec(astra_home, astra_cmd)

                self.log.info('----- pack results data -------')
                runner.exec(wsl_path, f'zip -r {astra.RACE_ZIP} {astra.DATA_DIR}')
                runner.exec(wsl_path, f'zip -r {astra.RACE_ZIP} {astra.LHCD_DIR}')

            zip_path = work_space.get_path('RaceModel').joinpath(f'{task.name}.zip')
            race_zip_file = str(zip_path)
            src = f'{astra_home}/{astra_user}/{astra.RACE_ZIP}'
            runner.get_file(src, race_zip_file)
            self.log.info('finish')
            with zipfile.ZipFile(race_zip_file, 'a', compression=zipfile.ZIP_DEFLATED, compresslevel=2) as zip:
                if task_list:
                    dump = task_list.model_dump_json(indent=2)
                    zip.writestr(astra.TASK_LIST_JSON, dump)
                if self.log_file is not None:
                    zip.write(self.log_file, arcname=astra.KERNEL_LOG)
        else:
            self.log.error(res)
            self.log.info("Вычисления завершены")
            return 1
        self.log.info("Вычисления завершены")
        return return_code
