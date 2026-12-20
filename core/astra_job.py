# astra_job.py
"""Оркестрация расчёта ASTRA без привязки к GUI/потокам.

Вынесено из ``core/kernel.py: Kernel._run_astra`` (шаг 1 рефакторинга,
``TODO/core-kernel-refactor.md``). ``AstraJob`` не знает про Tk и потоки:
получает логгер (и путь к файловому логу) и выполняет расчёт синхронно.
"""

import zipfile

from loguru import logger
from returns.pipeline import is_successful

from AstraBox import Config, RaceZip
from AstraBox.Task import Task, TaskList
from astra_box.workspace_compat import WorkspaceAdapter
from core import wsl


class AstraJob:
    """Профиль ASTRA → RaceZip → WSL → упаковка и выгрузка результатов."""

    def __init__(self, log=None, log_file: str | None = None) -> None:
        self.log = log if log is not None else logger
        self.log_file = log_file

    def run(self, work_space: WorkspaceAdapter, task: Task, options: str) -> None:
        self.log.info("try start ASTRA")
        runner = wsl.create_runner(self.log)

        astra_profile = Config.get_astra_profile(task.astra_profile)
        self.log.info(f'astra profile: {astra_profile}')
        if not runner.check_astra_profile(astra_profile):
            self.log.error('ASTRA is not available')
            return
        astra_user = astra_profile["profile"]
        astra_home = astra_profile["home"]

        wsl_path = f'{astra_home}/{astra_user}'
        self.log.info(f'start task {task.name}')

        runner.clear_work_folders(astra_home, astra_user)

        res = RaceZip.create_race_zip(work_space, task)
        if is_successful(res):
            zip_file = res.unwrap()
            runner.put_file(zip_file, wsl_path)
            runner.exec(wsl_path, 'unzip -o race_data.zip')

            task_list = None

            if task.exp == '*.*':
                # мультизапуск отложен (см. TODO/headless-run-cli.md)
                task_list = TaskList(main_task=task)
            else:
                astra_cmd = f'./run_astra.sh {astra_user} {task.exp} {task.equ} {options}'
                self.log.info(f'run: {astra_cmd}')
                runner.start_exec(astra_home, astra_cmd)

                self.log.info('----- pack results data -------')
                runner.exec(wsl_path, 'zip -r race_data.zip dat')
                runner.exec(wsl_path, 'zip -r race_data.zip lhcd')

            zip_path = work_space.get_path('RaceModel').joinpath(f'{task.name}.zip')
            race_zip_file = str(zip_path)
            src = f'{astra_home}/{astra_user}/race_data.zip'
            runner.get_file(src, race_zip_file)
            self.log.info('finish')
            with zipfile.ZipFile(race_zip_file, 'a', compression=zipfile.ZIP_DEFLATED, compresslevel=2) as zip:
                if task_list:
                    dump = task_list.model_dump_json(indent=2)
                    zip.writestr('task_list.json', dump)
                if self.log_file is not None:
                    zip.write(self.log_file, arcname="kernel.log")
        else:
            self.log.error(res)
        self.log.info("Вычисления завершены")
