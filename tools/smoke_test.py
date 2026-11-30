"""Headless smoke-тест Astra-Box.

Проверяет, что:
  1. все модули проекта импортируются без GUI;
  2. работает базовая доменная логика (workspace, Task, Config).

НЕ требует дисплея, WSL и ASTRA. Не запускает расчёты.

Запуск:
    .\\.venv\\Scripts\\python.exe tools\\smoke_test.py
    uv run python tools/smoke_test.py

Код возврата 0 — всё ок, 1 — есть ошибки.
"""
from __future__ import annotations

import importlib
import pkgutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
for _path in (ROOT, SRC):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

failures: list[tuple[str, BaseException]] = []


def check(name: str, fn) -> None:
    try:
        fn()
        print(f"  OK   {name}")
    except BaseException as e:  # noqa: BLE001 - smoke-тест должен ловить всё
        failures.append((name, e))
        print(f"  FAIL {name}: {type(e).__name__}: {e}")


def import_package_tree(package_name: str) -> None:
    """Импортирует пакет и все его подмодули (без GUI-окна)."""
    pkg = importlib.import_module(package_name)
    for mod in pkgutil.walk_packages(pkg.__path__, prefix=f"{package_name}."):
        importlib.import_module(mod.name)


def task_roundtrip_check() -> None:
    from AstraBox.Task import Task

    t = Task(exp="a.exp", equ="b.equ", title="smoke")
    t2 = Task.load(t.dump())
    assert t2.exp == "a.exp", t2.exp
    assert t2.equ == "b.equ", t2.equ
    assert t2.title == "smoke", t2.title


def config_check() -> None:
    import AstraBox.Config as Config

    cfg = Config.get()
    assert "Astra Profiles" in cfg, "no 'Astra Profiles' section"


def model_create_check() -> None:
    from astra_box.workspace_layers import WorkspaceNavigator

    with tempfile.TemporaryDirectory() as tmp:
        nav = WorkspaceNavigator(tmp).ensure()
        model = nav.create("SpectrumModel", "gauss")
        assert model is not None, "nav.create('SpectrumModel', 'gauss') returned None"


def navigator_check() -> None:
    from astra_box.workspace_layers import WorkspaceNavigator

    with tempfile.TemporaryDirectory() as tmp:
        nav = WorkspaceNavigator(tmp).ensure()
        assert nav.is_workspace(), "WorkspaceNavigator.is_workspace() is False"
        for layer in (nav.exp, nav.equ, nav.sbr, nav.races):
            assert layer.exists(), f"layer {layer.NAME} was not created"


def adapter_check() -> None:
    from astra_box.workspace_compat import WorkspaceAdapter
    from astra_box.workspace_layers import WorkspaceNavigator

    with tempfile.TemporaryDirectory() as tmp:
        adapter = WorkspaceAdapter(WorkspaceNavigator(tmp), confirm=lambda _: True)
        assert adapter.location == tmp, adapter.location
        assert adapter.folder("ExpModel") is not None, "folder('ExpModel') == None"


def main() -> int:
    print("[1/5] imports")
    check("import AstraBox.*", lambda: import_package_tree("AstraBox"))
    check("import core.*", lambda: import_package_tree("core"))
    check("import astra_box.*", lambda: import_package_tree("astra_box"))

    print("[2/5] navigator + adapter")
    check("WorkspaceNavigator ensure/layers", navigator_check)
    check("WorkspaceAdapter folder()", adapter_check)

    print("[3/5] Task")
    check("Task dump/load round-trip", task_roundtrip_check)

    print("[4/5] Config")
    check("Config.get()", config_check)

    print("[5/5] model create")
    check("nav.create('SpectrumModel', 'gauss')", model_create_check)

    print()
    if failures:
        print(f"FAILED: {len(failures)} checks")
        return 1
    print("ALL OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
