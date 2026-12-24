"""Headless-запуск расчёта ASTRA из командной строки (CLI).

Собирает ``Task`` (недостающие поля берутся из ``races/last_task`` workspace),
запускает ``AstraJob`` в headless-режиме (без окна WSL, стриминг вывода в лог,
таймаут) и печатает путь к архиву с результатами.

Примеры:
    python tools/run_task.py --workspace D:\\Code\\FRTC_v8
    python tools/run_task.py --workspace D:\\Code\\FRTC_v8 --name test_run --timeout 300
    python tools/run_task.py --workspace D:\\Code\\FRTC_v8 ^
        --exp FT2_base.exp --equ FT2_base.equ ^
        --frtc FT2_base.frtc --spectrum gauss_N4.spm ^
        --profile "Astra-6 a4" --options no_pause --timeout 600

Коды возврата: 0 — успех; 124 — таймаут (архив с частичными результатами
собран); 1 — инфраструктурный сбой / ошибка аргументов.
"""
from __future__ import annotations

import argparse
import os
import sys
from datetime import datetime
from pathlib import Path

from loguru import logger

from astra_box import astra, config
from astra_box.task import Task
from astra_box.workspace.compat import WorkspaceAdapter
from astra_box.workspace.layers import WorkspaceNavigator
from astra_box.engine.astra_job import TIMEOUT_RC, AstraJob

ROOT = Path(__file__).resolve().parent.parent
LOGS_DIR = ROOT / "logs"

PROFILE_FIELDS = ("exp", "equ", "frtc", "spectrum", "astra_profile")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="run_task.py",
        description="Headless-запуск расчёта ASTRA (без GUI).",
    )
    parser.add_argument(
        "--workspace", required=True,
        help="корень workspace (папка с exp/equ/frtc/spectrum/races)",
    )
    parser.add_argument(
        "--name", default=None,
        help="имя архива races/<name>.zip (по умолчанию — timestamp)",
    )
    parser.add_argument("--exp", default=None, help="имя файла в слое exp")
    parser.add_argument("--equ", default=None, help="имя файла в слое equ")
    parser.add_argument("--frtc", default=None, help="имя файла в слое frtc")
    parser.add_argument("--spectrum", default=None, help="имя файла в слое spectrum")
    parser.add_argument("--profile", default=None, help="ключ профиля из data/config.json")
    parser.add_argument(
        "--options", default=astra.DEFAULT_RUN_OPTION,
        help=f"4-й аргумент {astra.RUN_SCRIPT} (по умолчанию {astra.DEFAULT_RUN_OPTION})",
    )
    parser.add_argument(
        "--timeout", type=int, default=None,
        help="таймаут расчёта в секундах (0 — без таймаута; по умолчанию — "
             "Run.timeout из data/config.json)",
    )
    return parser


def make_task(args: argparse.Namespace, workspace: WorkspaceAdapter) -> Task:
    """Собрать ``Task``: флаги CLI перекрывают значения из ``races/last_task``."""
    base = workspace.get_last_task()
    return Task(
        name=args.name or datetime.now().strftime("%Y_%m_%d_%H_%M_%S"),
        title=base.title,
        exp=args.exp if args.exp is not None else base.exp,
        equ=args.equ if args.equ is not None else base.equ,
        frtc=args.frtc if args.frtc is not None else base.frtc,
        spectrum=args.spectrum if args.spectrum is not None else base.spectrum,
        astra_profile=args.profile if args.profile is not None else base.astra_profile,
    )


def validate_task(task: Task) -> str | None:
    """Вернуть текст ошибки, если задача неполная/некорректная, иначе None."""
    missing = [name for name in PROFILE_FIELDS if not getattr(task, name)]
    if missing:
        return (
            "не заданы поля задачи: " + ", ".join(missing)
            + " (укажите флагами CLI или в races/last_task)"
        )
    profiles = config.get_astra_profile_list()
    if task.astra_profile not in profiles:
        return (
            f"профиль ASTRA {task.astra_profile!r} не найден в data/config.json; "
            f"доступны: {', '.join(profiles)}"
        )
    return None


def setup_logger(log_file: Path):
    """Лог в stdout и файл (он же кладётся в архив как kernel.log)."""
    logger.remove()
    logger.add(
        sys.stdout,
        level="INFO",
        format="{time:HH:mm:ss} | {level} | {message}",
        colorize=False,
    )
    logger.add(
        str(log_file),
        level="INFO",
        format="{time:YYYY-MM-DD HH:mm:ss} | {level} | {message}",
        colorize=False,
        mode="w",
    )
    return logger


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    workspace_root = Path(args.workspace).expanduser().resolve()
    if not workspace_root.is_dir():
        print(f"workspace не найден: {workspace_root}", file=sys.stderr)
        return 1

    # Config читает data/config.json относительно cwd: если запуск был не из
    # корня репозитория — переходим туда (пути к workspace уже абсолютные).
    if (
        not (Path.cwd() / "data" / "config.json").exists()
        and (ROOT / "data" / "config.json").exists()
    ):
        os.chdir(ROOT)

    workspace = WorkspaceAdapter(WorkspaceNavigator(workspace_root), confirm=lambda _name: True)
    task = make_task(args, workspace)

    error = validate_task(task)
    if error:
        print(f"ошибка: {error}", file=sys.stderr)
        return 1

    timeout_s = args.timeout if args.timeout is not None else config.get_run_timeout()
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    log_file = LOGS_DIR / f"run_task_{task.name}.log"
    log = setup_logger(log_file)

    log.info(f"workspace: {workspace_root}")
    log.info(f"task: {task.model_dump()}")
    log.info(f"timeout: {timeout_s} с" if timeout_s else "timeout: нет")

    status = AstraJob(log, str(log_file), headless=True, timeout_s=timeout_s).run(
        workspace, task, args.options
    )

    zip_path = workspace.get_path("RaceModel") / f"{task.name}.zip"
    if status == 0:
        log.info(f"архив: {zip_path}")
    elif status == TIMEOUT_RC:
        log.warning(f"таймаут {timeout_s} с — частичные результаты: {zip_path}")
    else:
        log.error(f"расчёт не выполнен (статус {status})")
    return status


if __name__ == "__main__":
    raise SystemExit(main())
