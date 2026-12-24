"""Headless-запуск в WSL: тесты ``WSLRunner.run_headless`` без запуска WSL."""

from astra_box.engine.runners import wsl

WORK_DIR = "/home/u/ASTRA-6"
ASTRA_CMD = "./run_astra.sh a4 e.exp q.equ no_pause"


class FakeLog:
    def __init__(self):
        self.messages = []

    def info(self, msg):
        self.messages.append(("INFO", msg))

    def error(self, msg):
        self.messages.append(("ERROR", msg))


def make_runner(monkeypatch, rc=0):
    """WSLRunner, у которого ``progress_run`` только записывает команду."""
    calls = []

    async def fake_progress_run(cmd, log):
        calls.append(cmd)
        return rc

    monkeypatch.setattr(wsl, "progress_run", fake_progress_run)
    return wsl.WSLRunner(FakeLog()), calls


def test_run_headless_without_timeout(monkeypatch):
    runner, calls = make_runner(monkeypatch)

    rc = runner.run_headless(WORK_DIR, ASTRA_CMD)

    assert rc == 0
    assert calls == [f"wsl --cd {WORK_DIR} {ASTRA_CMD}"]


def test_run_headless_with_timeout_wraps_gnu_timeout(monkeypatch):
    runner, calls = make_runner(monkeypatch)

    rc = runner.run_headless(WORK_DIR, ASTRA_CMD, timeout_s=600)

    assert rc == 0
    assert calls == [
        f"wsl --cd {WORK_DIR} timeout -k {wsl.HEADLESS_KILL_GRACE} 600 {ASTRA_CMD}"
    ]


def test_run_headless_zero_timeout_means_no_timeout(monkeypatch):
    runner, calls = make_runner(monkeypatch)

    runner.run_headless(WORK_DIR, ASTRA_CMD, timeout_s=0)

    assert calls == [f"wsl --cd {WORK_DIR} {ASTRA_CMD}"]


def test_run_headless_returns_timeout_code(monkeypatch):
    runner, calls = make_runner(monkeypatch, rc=124)

    rc = runner.run_headless(WORK_DIR, ASTRA_CMD, timeout_s=60)

    assert rc == 124
    assert any(msg.startswith("exec (headless)") for _, msg in runner.log.messages)
    assert ("INFO", "return code: 124") in runner.log.messages


def test_decode_line_handles_non_ascii_and_broken_bytes():
    assert wsl._decode_line(b"hello\n") == "hello"
    assert wsl._decode_line("привет\r\n".encode("utf-8")) == "привет"
    assert "\ufffd" in wsl._decode_line(b"\xff\xfe abc")
