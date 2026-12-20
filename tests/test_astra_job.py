"""Шаг 1 рефакторинга ``core/kernel.py``: headless-тесты ``core/astra_job.py``.

Оркестрация расчёта ASTRA проверяется через моки ``WSLRunner``/``Config``/
``RaceZip``. Без GUI, WSL и ASTRA.
"""

import zipfile
from pathlib import Path

from returns.result import Failure, Success

from AstraBox.Task import Task
from astra_box.workspace_compat import WorkspaceAdapter
from astra_box.workspace_layers import WorkspaceNavigator
from core import astra_job
from core.kernel import Kernel

PROFILE = {"home": "/home/tmp8/ASTRA-6", "profile": "a4"}
WSL_PATH = "/home/tmp8/ASTRA-6/a4"


class FakeLog:
    def __init__(self):
        self.messages = []

    def info(self, msg):
        self.messages.append(("INFO", msg))

    def error(self, msg):
        self.messages.append(("ERROR", msg))

    def warning(self, msg):
        self.messages.append(("WARNING", msg))

    def exception(self, msg):
        self.messages.append(("EXCEPTION", msg))


class FakeRunner:
    """Запоминает вызовы ``WSLRunner`` и имитирует скачивание архива."""

    def __init__(self, log):
        self.log = log
        self.calls = []
        self.astra_available = True
        self.headless_rc = 0

    def check_astra_profile(self, astra_profile):
        self.calls.append(("check_astra_profile", astra_profile))
        return self.astra_available

    def clear_work_folders(self, astra_home, astra_user):
        self.calls.append(("clear_work_folders", astra_home, astra_user))

    def put_file(self, local_src, wsl_dst):
        self.calls.append(("put_file", local_src, wsl_dst))

    def exec(self, wsl_work_folder, command):
        self.calls.append(("exec", wsl_work_folder, command))

    def start_exec(self, wsl_work_folder, command):
        self.calls.append(("start_exec", wsl_work_folder, command))

    def run_headless(self, wsl_work_folder, command, timeout_s=None):
        self.calls.append(("run_headless", wsl_work_folder, command, timeout_s))
        return self.headless_rc

    def get_file(self, wsl_src, local_dst):
        self.calls.append(("get_file", wsl_src, local_dst))
        # имитируем скачанный с WSL архив с результатами расчёта
        with zipfile.ZipFile(local_dst, "w") as zip:
            zip.writestr("dat/probe.txt", "ok")
            zip.writestr("task.json", "{}")


def make_task(**kwargs) -> Task:
    params = dict(
        name="test_run",
        title="Test",
        exp="e.exp",
        equ="q.equ",
        frtc="f.frtc",
        spectrum="s.spm",
        astra_profile="Astra-6 a4",
    )
    params.update(kwargs)
    return Task(**params)


def make_workspace(tmp_path: Path) -> WorkspaceAdapter:
    return WorkspaceAdapter(WorkspaceNavigator(tmp_path), confirm=lambda name: True)


def setup_env(monkeypatch, tmp_path, *, race_result=None):
    """Подменяет WSL/Config/RaceZip, возвращает (runner, log, input_zip)."""
    runner = FakeRunner(None)
    log = FakeLog()

    monkeypatch.setattr(astra_job.wsl, "create_runner", lambda _log: runner)
    monkeypatch.setattr(astra_job.Config, "get_astra_profile", lambda _name: PROFILE)

    input_zip = tmp_path / "race_data.zip"
    with zipfile.ZipFile(input_zip, "w") as zip:
        zip.writestr("exp/e.exp", "D")
    if race_result is None:
        race_result = Success(input_zip)
    monkeypatch.setattr(
        astra_job.RaceZip, "create_race_zip", lambda _ws, _task: race_result
    )
    return runner, log, input_zip


def test_full_run_sequence_and_zip(tmp_path, monkeypatch):
    runner, log, input_zip = setup_env(monkeypatch, tmp_path)
    log_file = tmp_path / "kernel.log"
    log_file.write_text("kernel log line", encoding="utf-8")

    workspace = make_workspace(tmp_path)
    task = make_task()

    status = astra_job.AstraJob(log, str(log_file)).run(workspace, task, "no_pause")

    assert status == 0
    dest_zip = str(tmp_path / "races" / "test_run.zip")
    assert runner.calls == [
        ("check_astra_profile", PROFILE),
        ("clear_work_folders", "/home/tmp8/ASTRA-6", "a4"),
        ("put_file", input_zip, WSL_PATH),
        ("exec", WSL_PATH, "unzip -o race_data.zip"),
        ("start_exec", "/home/tmp8/ASTRA-6", "bash ./run_astra.sh a4 e.exp q.equ no_pause"),
        ("exec", WSL_PATH, "zip -r race_data.zip dat"),
        ("exec", WSL_PATH, "zip -r race_data.zip lhcd"),
        ("get_file", f"{WSL_PATH}/race_data.zip", dest_zip),
    ]

    with zipfile.ZipFile(dest_zip) as zip:
        assert set(zip.namelist()) == {"dat/probe.txt", "task.json", "kernel.log"}
        assert zip.read("kernel.log").decode("utf-8") == "kernel log line"


def test_astra_not_available_aborts(tmp_path, monkeypatch):
    runner, log, _ = setup_env(monkeypatch, tmp_path)
    runner.astra_available = False

    status = astra_job.AstraJob(log).run(make_workspace(tmp_path), make_task(), "no_pause")

    assert status == 1
    assert runner.calls == [("check_astra_profile", PROFILE)]
    assert not (tmp_path / "races" / "test_run.zip").exists()
    assert ("ERROR", "ASTRA is not available") in log.messages


def test_race_zip_failure_aborts_before_wsl_run(tmp_path, monkeypatch):
    runner, log, _ = setup_env(monkeypatch, tmp_path, race_result=Failure("boom"))

    status = astra_job.AstraJob(log).run(make_workspace(tmp_path), make_task(), "no_pause")

    assert status == 1
    commands = [call[0] for call in runner.calls]
    assert commands == ["check_astra_profile", "clear_work_folders"]
    assert not (tmp_path / "races" / "test_run.zip").exists()
    assert any(level == "ERROR" for level, _ in log.messages)


def test_headless_uses_run_headless_with_timeout(tmp_path, monkeypatch):
    runner, log, _ = setup_env(monkeypatch, tmp_path)

    status = astra_job.AstraJob(log, headless=True, timeout_s=600).run(
        make_workspace(tmp_path), make_task(), "no_pause"
    )

    assert status == 0
    assert (
        "run_headless",
        "/home/tmp8/ASTRA-6",
        "bash ./run_astra.sh a4 e.exp q.equ no_pause",
        600,
    ) in runner.calls
    assert not any(call[0] == "start_exec" for call in runner.calls)
    assert (tmp_path / "races" / "test_run.zip").exists()


def test_headless_timeout_still_packs_results(tmp_path, monkeypatch):
    runner, log, _ = setup_env(monkeypatch, tmp_path)
    runner.headless_rc = astra_job.TIMEOUT_RC
    log_file = tmp_path / "kernel.log"
    log_file.write_text("log", encoding="utf-8")

    status = astra_job.AstraJob(log, str(log_file), headless=True, timeout_s=60).run(
        make_workspace(tmp_path), make_task(), "no_pause"
    )

    assert status == 124
    assert any(level == "WARNING" and "таймаут" in msg for level, msg in log.messages)
    dest_zip = tmp_path / "races" / "test_run.zip"
    assert dest_zip.exists()
    with zipfile.ZipFile(dest_zip) as zip:
        assert "kernel.log" in zip.namelist()
        assert "dat/probe.txt" in zip.namelist()


def test_headless_unexpected_rc_is_reported(tmp_path, monkeypatch):
    runner, log, _ = setup_env(monkeypatch, tmp_path)
    runner.headless_rc = 127

    status = astra_job.AstraJob(log, headless=True).run(
        make_workspace(tmp_path), make_task(), "no_pause"
    )

    assert status == 127
    assert any(level == "WARNING" and "127" in msg for level, msg in log.messages)


def test_kernel_delegates_to_astra_job(monkeypatch):
    calls = []

    class StubJob:
        def __init__(self, log, log_file):
            calls.append(("init", log, log_file))

        def run(self, work_space, task, options):
            calls.append(("run", work_space, task, options))

    monkeypatch.setattr("core.kernel.AstraJob", StubJob)

    # без вызова __init__: не создаём loguru-обработчики и logs/kernel_N.log
    kernel = Kernel.__new__(Kernel)
    kernel.log = "log"
    kernel.log_file = "logs/kernel_1.log"
    kernel._run_astra("ws", "task", "no_pause")

    assert calls == [
        ("init", "log", "logs/kernel_1.log"),
        ("run", "ws", "task", "no_pause"),
    ]
