# AGENTS.md — инструкции для ИИ-агента (pi)

Этот файл читается агентом автоматически при работе в каталоге проекта.
Держи его в актуальном состоянии при изменении архитектуры.

## Правила для агента

- **Не менять код без одобрения идеи человеком.** Сначала описать предлагаемое изменение
  (что, зачем, какие файлы, риски) и дождаться явного «да». Только после одобрения
  писать/править код. Мелкие правки в этой памятке (`AGENTS.md`) и в файлах
  `TODO/` под это правило не попадают.
- **Подписывать коммиты.** В конце сообщения коммита — суффикс `[<agent name>/<model name>]`,
  например: `fix: add missing os import in Window.py [pi/deepseek-v4.1-flash]`.
  Агент подставляет свои реальные имя и модель (те, от имени которых сделан коммит);
  чужое имя, в т.ч. `pi`, хардкодить нельзя — у другого агента/модели суффикс будет свой.
- **Перед push всегда спрашивай пользователя.** Не выполняй `git push` / `git push --force`
  без явного подтверждения. `git commit` локально делать можно, но перед отправкой на remote — уточни.

## Что это за проект

**Astra-Box** — десктопное приложение на Python/Tkinter: графическая обёртка для
физического кода **ASTRA** (нагрев плазмы, LHCD/FRTC). Позволяет собирать
конфигурации расчётов, запускать их в **WSL2** и визуализировать результаты.

- Версия: см. `pyproject.toml` (`project.version`), история — `CHANGELOG.md`.
- Язык кода и комментариев — **русский**. Сохраняй это.
- GUI — русский/английский вперемешку (как в существующем коде).

## Окружение

- Python `>= 3.12` (в этом репо `.venv` — 3.13).
- Менеджер зависимостей — **uv** (`uv.lock`, `run.bat`, `update.bat`).
  Команда `uv` может отсутствовать в PATH — тогда используй `.venv\Scripts\python.exe`.
- Зависимости: `numpy`, `matplotlib`, `pandas`, `pydantic`, `rich`,
  `tkinter-tooltip`, `f90nml`, `returns`, `loguru`.

### Установка и запуск

```powershell
uv sync                 # update.bat
uv run python main.py   # run.bat
# либо
.\.venv\Scripts\python.exe main.py
```

### Ограничения среды

- **GUI требует дисплей.** Запуск `main.py` открывает окно Tkinter.
- **Запуск расчётов работает только на Windows + WSL2 + установленный ASTRA.**
  `core/wsl.py` использует `ctypes.windll` и команду `wsl`.
- Без WSL/ASTRA можно и нужно проверять **импорты, модели, работу с workspace,
  парсинг/генерацию nml и JSON** — они не требуют ни дисплея, ни WSL.

## Проверка изменений (definition of done)

Прогоняй перед тем, как считать задачу выполненной:

```powershell
# 1. Синтаксис/байткод всех модулей
.\.venv\Scripts\python.exe -m compileall -q AstraBox core main.py

# 2. Headless smoke-тест (импорт всех модулей + базовая доменная логика)
.\.venv\Scripts\python.exe tools\smoke_test.py
```

`tools/smoke_test.py` не требует GUI, WSL и ASTRA. Если добавил новый модуль —
он подхватится тестом автоматически (обход пакетов `AstraBox` и `core`).

## Карта кода

```
main.py                     точка входа: App.App().mainloop()
AstraBox/
├── App.py                  tk.Tk (скрытый) + создание окна Windows
├── Window.py               главное окно (Toplevel), меню, роутинг страниц
├── WorkSpace.py            модель рабочего пространства: Folder / FolderItem
├── Task.py                 pydantic-модель задания (единица запуска)
├── RaceZip.py              сборка race_data.zip из моделей workspace
├── Config.py               data/config.json — профили ASTRA
├── History.py              data/history.json — недавние workspace
├── Models/                 pydantic-модели файлов и результатов
├── Pages/                  страницы рабочей зоны (по типу модели)
├── Views/                  вьюхи/панели внутри страниц
├── RaceTab/                вкладки результатов расчёта (траектории, спектры…)
├── ToolBox/                графики matplotlib
└── Dialogs/                диалоги настроек
core/
├── kernel.py               АКТИВНЫЙ запуск: Kernel (поток + loguru + очередь)
└── wsl.py                  АКТИВНЫЙ WSL: WSLRunner (put/get/exec/check)
script/                     bash-скрипты для запуска ASTRA внутри WSL
data/                       config.json, history.json, geo.ini (в git не хранятся)
docs/                       документация (README.md — описание интерфейса)
```

## ⚠️ Активная vs устаревшая реализация (главное!)

Есть **два параллельных набора** модулей запуска. Не перепутай:

| Модуль | Статус | Примечание |
|---|---|---|
| `core/kernel.py`, `core/wsl.py` | **АКТИВНЫЕ** | Поток (`threading`), `loguru`, класс `WSLRunner`. Используются `Pages/RunAstraPage.py` (`from core.kernel import Kernel`). |
| `AstraBox/Kernel.py`, `AstraBox/WSL.py` | **УСТАРЕВШИЕ** | `asyncio` + `logging`, никем не импортируются (кроме `Kernel`→`WSL`). Не развивать. |

При рефакторинге запуска правь `core/`, а не `AstraBox/Kernel.py`/`AstraBox/WSL.py`.

Аналогично есть версии модулей `_v1` и `_v2`:
- `SpectrumModel_v1.py` / `SpectrumView_v1.py` — **используются** для старого формата
  RT-модели (`RTModel`, `RaceModel`, `RayTracingPage`, `SpectrumPage`).
- `SpectrumModel_v2.py` — для нового формата FRTC (`Task.frtc` + `Task.spectrum`).
- Обе версии живые, это не дубликаты-ошибка.
- `TrajectoryPlot.py` и `TrajectoryPlot_v2.py` — оба используются в `RaceTab/TrajectoryView.py`.

## Доменная модель и форматы

**Workspace** — папка пользователя. `WorkSpace.open()` создаёт/читает подпапки
(`default_catalog` в `WorkSpace.py`):

| Папка | content_type | Расширения |
|---|---|---|
| `exp` | `ExpModel` | `.exp` |
| `equ` | `EquModel` | `.equ` |
| `sbr` | `SbrModel` | `.f`, `.f90` |
| `ray_tracing` | `RTModel` | `.rt` |
| `frtc` | `FRTCModel` | `.frtc` |
| `spectrum` | `SpectrumModel` | `.spm` |
| `races` | `RaceModel` | `.zip` (результаты) |
| `spectrum_data`, `tmp`, `doc` | — | служебные |

**Task** (`AstraBox/Task.py`, pydantic) — единица запуска:
`name`, `title`, `exp`, `equ`, `rt?`, `frtc?`, `spectrum?`, `astra_profile`.
Сохраняется в `races/last_task`, дублируется в `task.json` внутри архива.

**Профили ASTRA** — `data/config.json` (`Config.get_astra_profile`),
дефолты — `AstraBox/Models/AstraProfiles.py`.

**История** — `data/history.json` (`AstraBox/History.py`).

## Поток запуска расчёта

1. `Pages/RunAstraPage.py` собирает `Task` из `ConfigPanel` → `Kernel.start(...)`.
2. `core/kernel.py: Kernel._run_astra` (в отдельном потоке):
   - `RaceZip.create_race_zip(work_space, task)` → `race_data.zip`;
   - `WSLRunner.put_file` → `unzip` в `{astra_home}/{astra_user}`;
   - `runner.start_exec(home, './run_astra.sh ...')`;
   - упаковка результатов (`zip -r race_data.zip dat lhcd`) и `runner.get_file`
     обратно в `workspace/races/{task.name}.zip`.
3. В архив дописываются `task.json` и `kernel.log`.
4. Логи ядра: `logs/kernel_{id}.log` + сообщения в очередь GUI.

## Конвенции кода

- **Модели** — pydantic `BaseModel`; соглашения: `from_file`, `get_dump`/`get_text`,
  `export_to_nml`, `model_dump_json`. Смотри соседние модели в `AstraBox/Models/`.
- **Ошибки/пути** — библиотека `returns` (`Result`/`Success`/`Failure`),
  проверка через `returns.pipeline.is_successful`. Не бросай исключения там,
  где соседний код возвращает `Result`.
- **Логирование** — `loguru` в `core/`, `logging` в легаси. Не смешивай.
- **Импорты** — абсолютные: `AstraBox.*`, `core.*`. Добавляй `AstraBox/__init__.py`
  не нужен (уже пустой).
- **UI** — Tkinter/ttk. Страница — во `Pages/`, вьюха — во `Views/`,
  график matplotlib — в `ToolBox/`. Регистрация типа модели → страница —
  `Window.py: show_FolderItem` (match по `model_kind`).
- **Не добавляй** новые внешние зависимости без обновления `pyproject.toml`
  и `uv.lock`.

## Известные баги и техдолг (кандидаты на исправление)

- `AstraBox/Window.py` — методы `open_doc`/`show_about` используют `os`, но
  `import os` отсутствует (NameError при вызове Help).
- `AstraBox/Models/ModelFactory.py` — `get`, `get2`, `delete_model` вызывают
  несуществующие функции уровня модуля `WorkSpace.folder_content/folder/refresh_folder`.
  В `WorkSpace.py` это **методы класса** `WorkSpace`, а не функции модуля.
  Затрагивает старый путь RT v1 (`RaceZip.prepare_task_zip`, ветка `task.rt`).
- `AstraBox/Models/SpectrumModel_v1.py`, `AstraBox/Views/SpectrumView_v1.py` —
  ссылаются на удалённую `WorkSpace.get_location_path()` (закомментирована в
  `WorkSpace.py`).
- `main.py` импортирует `Window` и `History` без использования.
- `AstraBox/Kernel.py` — мёртвый код, ссылается на `WorkSpace.folder` как на функцию.

При исправлении этих мест — обновляй этот раздел.

## Git

- Основная ветка — `main`; версии помечены ветками `v.0.1.0`, `v.0.2.1`, `v.0.3.0`.
- Осмысленные коммиты; `CHANGELOG.md` ведётся на русском.
- `data/*` в git не хранится (см. `data/.gitignore`), кроме самого `.gitignore`.
- Не коммить `logs/`, `__pycache__/`, `*.log`, `.venv/`.
