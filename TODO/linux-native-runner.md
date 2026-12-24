# Astra-Box на Ubuntu без Windows/WSL (LocalRunner)

Статус: `[ ]` — план зафиксирован, не начато. Нужны **и GUI, и CLI**.

## Контекст

Сейчас запуск ASTRA зашит в Windows/WSL: `astra_box/engine/runners/wsl.py` (`WSLRunner`) выполняет
команды через `wsl --cd ...`, копирует файлы через UNC-пути `\\wsl$\...`,
открывает консольное окно Windows-командой `start wsl ...`. Цель — чтобы
Astra-Box целиком работал на Ubuntu native (без Windows и WSL), в двух режимах:
GUI (Tkinter) и headless-CLI (`tools/run_task.py`).

## Что уже портабельно (проверено по коду)

- `src/astra_box/` (Navigator, слои, `WorkspaceAdapter`, storage) — чистый Python/`pathlib`.
- `astra_box/models/*` (pydantic), `task`, `race_zip` — чистый Python.
- `astra_box/engine/job.py` (поток, `queue`, `loguru`), `engine/astra_job.py` — платформонезависимы
  (знают только интерфейс раннера).
- `tools/run_task.py` — argparse + `config` + `loguru`.
- GUI Tkinter + matplotlib (`TkAgg`) — кроссплатформенно (системно нужны
  `python3-tk`, X11/Wayland; `xdg-utils`).
- `script/run_astra.sh` — Linux-скрипт (Linux oneAPI `setvars.sh`), на Ubuntu родной.
- `astra_box/config.py` профили — `home`/`profile` уже Linux-пути.
- `astra_box/common/shell.py`, `fsprobe` — кроссплатформенные (`xdg-open`).
- `astra_box/common/wsl_discovery.py` — сам отключается при `os.name != "nt"`.

## Что Windows/WSL-specific (что менять)

1. **`astra_box/engine/runners/wsl.py` (`WSLRunner`) — весь раннер:**
   - `ctypes.windll` / `GetConsoleOutputCP` / `get_CP()` (Windows-only);
   - `win_wsl_path()` → `wsl wslpath -w`;
   - `put_file`/`get_file` — копирование по UNC `\\wsl$\...`;
   - `exec`/`run_headless` — префикс `wsl --cd <dir> <cmd>`;
   - `start_exec` — `start wsl ...` (команда `cmd.exe`, новое консольное окно);
   - `check_dir` — `wsl bash <dir>` (код 126 = «это каталог»).
2. **Мелочи GUI:**
   - `astra_box/gui/pages/run_astra_page.py:76` — `os.system(f'start notepad ...')`;
   - `astra_box/gui/window.py:136,140` — `os.system(f'start {help_path}/')`,
     `os.startfile(url)`;
   - `models/astra_profiles.py`/`config.py`/`astra.py` — поле `dest` с UNC-путями
     (в коде не используется — артефакт WSL).

## Целевая архитектура

Явный слой «бэкенд запуска»: интерфейс `Runner` с текущими методами
(`check_astra_profile`, `clear_work_folders`, `put_file`, `get_file`, `exec`,
`run_headless`, `start_exec`) и две реализации:

- **`WslRunner`** — как сейчас (Windows + WSL), без изменения поведения GUI.
- **`LocalRunner`** (`astra_box/engine/runners/local.py`) — Ubuntu native:
  - команды локально: `asyncio.create_subprocess_shell(cmd, cwd=...)`
    (вместо `wsl --cd ...`);
  - `put_file`/`get_file` — `shutil.copy` в локальной ФС (`win_wsl_path` не нужен);
  - `check_astra_profile` — `Path(home).is_dir()`;
  - `exec` / `run_headless` — тот же `progress_run` без префикса `wsl`,
    `timeout -k 10 <secs>` (GNU timeout в Ubuntu есть);
  - `start_exec` (GUI) — два варианта: (а) терминал-эмулятор
    (`xterm`/`gnome-terminal -- bash -c ...`) или (б) стримить вывод
    в GUI-лог через `run_headless`, а обрыв делать kill'ом группы процессов
    (окно консоли тогда не нужно вообще).

**Выбор бэкенда:** в `AstraProfile` (`astra_box/astra.py`) уже есть поле `type`
(default `'WSL'`), сейчас не используется. План: `type: "Local"` для
Ubuntu-профиля (`home: /home/<user>/ASTRA-6`, `profile: a4`, `dest` не нужен);
фабрика `create_runner(log, astra_profile)` выбирает класс по `type`
(fallback по `platform.system()`).

Прочее:
- `data/config.json` — читается через `appdata/paths.py` (`paths.data_dir()`,
  не зависит от cwd, есть env-override `ASTRA_BOX_DATA_DIR`); chdir-хака в
  `run_task.py` больше нет.
- `clear_work_folders` с `{v*,*.*}` — bash-глоб, в Ubuntu тот же bash.
- `DISPLAY`: на Ubuntu ASTRA откроет X-окно нативно; тема
  [`astra-no-display.md`](astra-no-display.md) остаётся для серверов/без
  рабочего стола.
- Системные пакеты Ubuntu: `python3-tk`, `xdg-utils` (в `pyproject.toml` не идут).

## Предлагаемые шаги

1. Абстракция `Runner`: вынести `WslRunner` под общий протокол/базовый класс,
   фабрика `create_runner(log, astra_profile)` — `AstraJob` и `Kernel` не
   меняют вызовов (только прокинуть `astra_profile`).
2. `astra_box/engine/runners/local.py: LocalRunner` — `check_astra_profile`, `clear_work_folders`,
   `put_file`, `get_file`, `exec`, `run_headless`; тесты (часть команд можно
   гонять реально на Linux, моки — для кросс-платформы CI).
3. GUI-режим `LocalRunner.start_exec`: выбрать (а) терминал-эмулятор или
   (б) стриминг в GUI-лог + кнопка Terminate (kill группы процессов).
4. GUI-мелочи: `start notepad` / `os.system('start ...')` / `os.startfile` →
   `astra_box.common.shell` (`open_in_default_app`/`open_folder`).
5. Профили `data/config.json`: пример `type: "Local"` (Ubuntu) + валидация.
6. Проверка: живой прогон на Ubuntu (GUI Run + `tools/run_task.py`), тесты,
   `AGENTS.md` (карта кода, «Поток запуска»).

## Открытые вопросы

1. GUI на Ubuntu: как показывать вывод расчёта и обрывать его — вариант (а)
   внешний терминал-эмулятор или (б) встроенный лог в GUI + Terminate?
2. Нужно ли на Ubuntu сохранять `AstraProfile.dest` (для открытия папок
   профиля в файловом менеджере) или поле можно оставить пустым/убрать?
3. Разрешать ли смешанные профили в одном `config.json` (WSL + Local) —
   фабрика по `type` это поддерживает бесплатно?

## Связь

- [`done/headless-run-cli.md`](done/headless-run-cli.md) — `run_headless`, `tools/run_task.py`.
- [`astra-no-display.md`](astra-no-display.md) — ASTRA без X-дисплея.
- `AGENTS.md` — «Поток запуска расчёта», «Активная vs устаревшая реализация».
