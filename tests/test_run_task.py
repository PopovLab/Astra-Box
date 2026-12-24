"""Headless-тесты CLI ``tools/run_task.py`` (без GUI и WSL)."""

import re
import subprocess
import sys
from pathlib import Path

from astra_box.appdata import config
from astra_box.run.task import Task
from astra_box.workspace.compat import WorkspaceAdapter
from astra_box.workspace.layers import WorkspaceNavigator
from tools import run_task

ROOT = Path(__file__).resolve().parent.parent
LAST_TASK = dict(
    name="prev",
    title="Prev",
    exp="e.exp",
    equ="q.equ",
    frtc="f.frtc",
    spectrum="s.spm",
    astra_profile="Astra-6 a4",
)


class FakeLog:
    def __init__(self):
        self.messages = []

    def info(self, msg):
        self.messages.append(("INFO", msg))

    def warning(self, msg):
        self.messages.append(("WARNING", msg))

    def error(self, msg):
        self.messages.append(("ERROR", msg))


def make_workspace(tmp_path) -> WorkspaceAdapter:
    ws = WorkspaceAdapter(WorkspaceNavigator(tmp_path), confirm=lambda _name: True)
    ws.save_last_task(Task(**LAST_TASK))
    return ws


def parse(argv):
    return run_task.build_parser().parse_args(argv)


def fake_config():
    return {
        "Astra Profiles": {"Astra-6 a4": {}, "Astra-7 a3": {}},
        "Run": {"timeout": 321},
    }


def make_stub_job(monkeypatch, status=0):
    calls = []

    class StubJob:
        def __init__(self, log, log_file, headless=False, timeout_s=None):
            calls.append(("init", log_file, headless, timeout_s))

        def run(self, work_space, task, options):
            calls.append(("run", task.name, task.exp, options))
            return status

    monkeypatch.setattr(run_task, "AstraJob", StubJob)
    return calls


def prepare(monkeypatch, tmp_path, status=0):
    monkeypatch.setattr(run_task, "LOGS_DIR", tmp_path / "logs")
    monkeypatch.setattr(run_task, "setup_logger", lambda log_file: FakeLog())
    monkeypatch.setattr(config, "get", fake_config)
    return make_stub_job(monkeypatch, status=status)


def test_import_does_not_pull_tkinter():
    code = (
        "import sys, tools.run_task; "
        "assert 'tkinter' not in sys.modules, 'tkinter imported'; print('ok')"
    )
    res = subprocess.run(
        [sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True
    )
    assert res.returncode == 0, res.stderr


def test_make_task_defaults_from_last_task(tmp_path):
    ws = make_workspace(tmp_path)

    task = run_task.make_task(parse(["--workspace", str(tmp_path)]), ws)

    assert task.exp == "e.exp"
    assert task.equ == "q.equ"
    assert task.frtc == "f.frtc"
    assert task.spectrum == "s.spm"
    assert task.astra_profile == "Astra-6 a4"
    assert task.title == "Prev"
    assert re.fullmatch(r"\d{4}_\d{2}_\d{2}_\d{2}_\d{2}_\d{2}", task.name)


def test_make_task_flags_override_last_task(tmp_path):
    ws = make_workspace(tmp_path)

    task = run_task.make_task(
        parse([
            "--workspace", str(tmp_path),
            "--name", "my_run",
            "--exp", "x.exp",
            "--profile", "Astra-7 a3",
        ]),
        ws,
    )

    assert task.name == "my_run"
    assert task.exp == "x.exp"
    assert task.astra_profile == "Astra-7 a3"
    assert task.equ == "q.equ"  # не задано флагом — из last_task


def test_validate_task_missing_fields(monkeypatch):
    monkeypatch.setattr(config, "get", fake_config)

    err = run_task.validate_task(Task(exp="e.exp"))

    assert err is not None
    assert "equ" in err and "frtc" in err and "spectrum" in err


def test_validate_task_unknown_profile(monkeypatch):
    monkeypatch.setattr(config, "get", fake_config)

    err = run_task.validate_task(
        Task(exp="e", equ="q", frtc="f", spectrum="s", astra_profile="Nope")
    )

    assert err is not None
    assert "Nope" in err and "Astra-6 a4" in err


def test_validate_task_ok(monkeypatch):
    monkeypatch.setattr(config, "get", fake_config)

    task = Task(exp="e", equ="q", frtc="f", spectrum="s", astra_profile="Astra-6 a4")

    assert run_task.validate_task(task) is None


def test_main_runs_headless_with_config_timeout(tmp_path, monkeypatch):
    calls = prepare(monkeypatch, tmp_path)
    make_workspace(tmp_path)

    rc = run_task.main(["--workspace", str(tmp_path)])

    assert rc == 0
    _, log_file, headless, timeout_s = calls[0]
    assert headless is True
    assert timeout_s == 321  # из config.get_run_timeout()
    assert log_file.endswith(".log")
    assert calls[1][0] == "run"
    assert calls[1][2:] == ("e.exp", "no_pause")
    assert re.fullmatch(r"\d{4}_\d{2}_\d{2}_\d{2}_\d{2}_\d{2}", calls[1][1])


def test_main_flag_overrides_timeout_name_and_options(tmp_path, monkeypatch):
    calls = prepare(monkeypatch, tmp_path)
    make_workspace(tmp_path)

    rc = run_task.main([
        "--workspace", str(tmp_path),
        "--name", "t1",
        "--timeout", "60",
        "--options", "pause",
    ])

    assert rc == 0
    assert calls[0][2:] == (True, 60)
    assert calls[1] == ("run", "t1", "e.exp", "pause")


def test_main_timeout_status_is_returned(tmp_path, monkeypatch):
    prepare(monkeypatch, tmp_path, status=124)
    make_workspace(tmp_path)

    rc = run_task.main(["--workspace", str(tmp_path)])

    assert rc == 124


def test_main_missing_workspace_returns_1(tmp_path, monkeypatch):
    calls = prepare(monkeypatch, tmp_path)

    rc = run_task.main(["--workspace", str(tmp_path / "nope")])

    assert rc == 1
    assert calls == []

def test_main_does_not_change_cwd(tmp_path, monkeypatch):
    prepare(monkeypatch, tmp_path)
    make_workspace(tmp_path)
    monkeypatch.chdir(tmp_path)

    rc = run_task.main(["--workspace", str(tmp_path)])

    assert rc == 0
    assert Path.cwd() == tmp_path
