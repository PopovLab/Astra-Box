# AGENTS.md — инструкции для ИИ-агента (pi)

Этот файл читается агентом автоматически при работе в каталоге проекта.
Держи его в актуальном состоянии при изменении архитектуры.

## Правила для агента

- **Не менять код без одобрения идеи человеком.** Сначала описать предлагаемое изменение
  (что, зачем, какие файлы, риски) и дождаться явного «да». Только после одобрения
  писать/править код. Мелкие правки в этой памятке (`AGENTS.md`) и в файлах
  `TODO/` под это правило не попадают.
- **Уточняющие вопросы приветствуются.** Если задача допускает несколько трактовок —
  спроси, не догадывайся. Вопрос формулируй полезно для размышления: сначала собери
  факты и проведи разведку, затем предложи конкретные варианты (а/б/в) с последствиями,
  чтобы было из чего выбирать. Round-trip — часть метода: он помогает человеку
  доформулировать задачу. Дробить одну задачу на мелкие уточнения не нужно — вопрос
  должен углублять понимание.
- **Подписывать коммиты.** В конце сообщения коммита — суффикс `[<agent name>/<model name>]`,
  например: `fix: add missing os import in Window.py [pi/deepseek-v4.1-flash]`.
  Агент подставляет свои реальные имя и модель (те, от имени которых сделан коммит);
  чужое имя, в т.ч. `pi`, хардкодить нельзя — у другого агента/модели суффикс будет свой.
- **Сообщения коммитов — только по-английски (ASCII).** Кириллица в теле коммита
  ломается при передаче через PowerShell (превращается в `?`); английский текст
  безопасен.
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

- Python `>= 3.14` (в этом репо `.venv` — 3.14; пин — `.python-version`).
- Менеджер зависимостей — **uv** (`uv.lock`, `run.bat`, `update.bat`).
  Команда `uv` может отсутствовать в PATH — тогда используй `.venv\Scripts\python.exe`.
- Зависимости: `numpy`, `matplotlib`, `pandas`, `pydantic`, `rich`,
  `tkinter-tooltip`, `f90nml`, `returns`, `loguru`. Dev-группа: `pytest`, `ruff`.

### Установка и запуск

```powershell
uv sync                 # update.bat
uv run python main.py   # run.bat
# либо
.\.venv\Scripts\python.exe main.py
```

`uv sync` ставит проект editable (`[tool.hatch.build.targets.wheel] packages =
["src/astra_box"]` в `pyproject.toml`), поэтому
`import astra_box` работает без `sys.path`-хака.

### Ограничения среды

- **GUI требует дисплей.** Запуск `main.py` открывает окно Tkinter.
- **Запуск расчётов работает только на Windows + WSL2 + установленный ASTRA.**
  `astra_box/engine/runners/wsl.py` использует `ctypes.windll` и команду `wsl`.
- Без WSL/ASTRA можно и нужно проверять **импорты, модели, работу с workspace,
  парсинг/генерацию nml и JSON** — они не требуют ни дисплея, ни WSL.

## Проверка изменений (definition of done)

Прогоняй перед тем, как считать задачу выполненной:

```powershell
# 1. Синтаксис/байткод всех модулей
.\.venv\Scripts\python.exe -m compileall -q src tools main.py

# 2. Headless smoke-тест (импорт всех модулей + базовая доменная логика)
.\.venv\Scripts\python.exe tools\smoke_test.py

# 3. Headless pytest (доменные тесты, не требуют GUI/WSL/ASTRA)
.\.venv\Scripts\python.exe -m pytest tests

# 4. Линтер (дефолтные правила ruff: E4/E7/E9/F)
.\.venv\Scripts\python.exe -m ruff check src tools tests main.py
```

`tools/smoke_test.py` и `tests/` не требуют GUI, WSL и ASTRA. Если добавил новый
модуль — он подхватится smoke-тестом автоматически (обход пакета `astra_box`).

Те же 4 шага гоняет CI (`.github/workflows/ci.yml`, `windows-latest`).

## Карта кода

```
main.py                     точка входа: App.App().mainloop()
src/astra_box/              единый пакет проекта
├── astra.py                знание о программе ASTRA: раскладка результатов/входов, запуск, платформа, имена обмена, профили
├── appdata/                пользовательские данные и настройки (без GUI и доменных моделей)
│   ├── paths.py            пути проекта (repo_root/data_dir/images_dir), не зависят от cwd
│   ├── config.py           data/config.json — профили ASTRA, таймаут
│   └── history.py          data/history.json — недавние workspace
├── run/                    единица запуска и сборка задания
│   ├── task.py             pydantic-модель задания Task/TaskList
│   └── race_zip.py         сборка race_data.zip из моделей workspace
├── models/                 pydantic-модели файлов и результатов
├── workspace/              слой workspace
│   ├── navigator.py        Navigator / LayerNavigator — только пути и ФС
│   ├── layers.py           типизированные слои + фасад WorkspaceNavigator
│   └── compat.py           WorkspaceAdapter — адаптер старого API WorkSpace
├── common/                 fsprobe / shell / wsl_discovery (порт из Wave2D)
├── engine/                 движок исполнения задач
│   ├── job.py              Job: поток + отмена + очередь + обработчики loguru
│   ├── kernel.py           Kernel — GUI-обёртка над Job для запуска ASTRA
│   ├── astra_job.py        AstraJob — оркестрация расчёта ASTRA (без Tk)
│   └── runners/wsl.py      WSLRunner (put/get/exec/check + run_headless)
└── gui/                    GUI-слой (Tkinter)
    ├── app.py              tk.Tk (скрытый) + создание окна Window
    ├── window.py           главное окно (Toplevel), меню, роутинг страниц
    ├── widgets/            общие виджеты (ui_element, widgets, combo_box,
    │                       image_button, slider, header_panel, rack_frame,
    │                       list_view, table_view, log_console, …)
    ├── pages/              страницы рабочей зоны (по типу модели)
    ├── views/              вьюхи/панели над моделями (frtc_view, spectrum_view, …)
    ├── plots/              графики matplotlib (maxwell_plot, spectrum_plot, …)
    ├── results/            вкладки результатов расчёта (бывший RaceTab)
    └── dialogs/            диалоги настроек
script/                     bash-скрипты для запуска ASTRA внутри WSL
tests/                      headless pytest (доменные тесты)
tools/smoke_test.py         headless smoke-тест
tools/run_task.py           headless-запуск расчёта ASTRA (CLI, без GUI)
data/                       config.json, history.json, geo.ini (в git не хранятся)
docs/                       документация (README.md — описание интерфейса)
```

## ⚠️ Активная vs устаревшая реализация (главное!)

Запуск ASTRA — **только** через `astra_box/engine/`:

| Модуль | Статус | Примечание |
|---|---|---|
| `astra_box/engine/job.py`, `engine/kernel.py`, `engine/astra_job.py`, `engine/runners/wsl.py` | **АКТИВНЫЕ** | Поток (`threading`), `loguru`, `WSLRunner`. `gui/pages/run_astra_page.py` (`from astra_box.engine.kernel import Kernel`); `Kernel` (обёртка над `Job`) → `AstraJob.run`. В `WSLRunner` есть `run_headless` (CLI): прямой `wsl --cd` со стримингом вывода, явным ожиданием и опциональным `timeout -k 10 <secs>` (rc=124). |
| `AstraBox/Kernel.py`, `AstraBox/WSL.py` | **УДАЛЕНЫ** | Легаси-дубли (`asyncio` + `logging`) убраны в фазе 5. |

Слой workspace: старый `AstraBox/WorkSpace.py` **удалён** (фаза 5). Живой слой —
`src/astra_box/workspace/`: `layers.py` (`WorkspaceNavigator` + типизированные
слои) и `compat.py` (`WorkspaceAdapter` — адаптер старого API
`WorkSpace` для `window`/`pages`/`views`/`run/race_zip`).

Версии модулей `_v2` (не путать с легаси!):
- `models/spectrum_model.py` (было `SpectrumModel_v2.py`) — формат FRTC
  (`Task.frtc` + `Task.spectrum`).
- `gui/plots/trajectory_plot.py` и `gui/plots/trajectory_plot_v2.py` — оба
  используются в `gui/results/trajectory_tab_view.py` (старый/новый формат
  файлов траекторий ASTRA).

Стек ray tracing (`RTModel`, `SpectrumModel_v1`, `SpectrumView_v1`,
`RayTracingPage`, слой `ray_tracing`) **удалён** в фазе 5 — RT больше не
используется. Архивы результатов старого формата (v1) больше не открываются.

## Доменная модель и форматы

**Workspace** — папка пользователя. `WorkspaceNavigator(root).ensure()`
(`src/astra_box/workspace/layers.py`) создаёт/читает подпапки-слои:

| Папка | content_type | Расширения |
|---|---|---|
| `exp` | `ExpModel` | `.exp` |
| `equ` | `EquModel` | `.equ` |
| `sbr` | `SbrModel` | `.f`, `.f90` |
| `frtc` | `FRTCModel` | `.frtc` |
| `spectrum` | `SpectrumModel` | `.spm` |
| `races` | `RaceModel` | `.zip` (результаты) |
| `spectrum_data`, `tmp`, `doc` | — | служебные |

**Task** (`astra_box/run/task.py`, pydantic) — единица запуска:
`name`, `title`, `exp`, `equ`, `frtc?`, `spectrum?`, `astra_profile`.
Сохраняется в `races/last_task`, дублируется в `task.json` внутри архива.

**Профили ASTRA** — `data/config.json` (`astra_box/appdata/config.py: get_astra_profile`),
дефолты — `astra_box/models/astra_profiles.py`.

**История** — `data/history.json` (`astra_box/appdata/history.py`).

## Поток запуска расчёта

1. `gui/pages/run_astra_page.py` собирает `Task` из `ConfigPanel` → `Kernel.start(...)`.
2. `astra_box/engine/kernel.py: Kernel.start` → `Job.start` (поток) →
   `engine/astra_job.py: AstraJob.run` (`work_space` — `WorkspaceAdapter`):
   - `run/race_zip.py: create_race_zip(work_space, task)` → `race_data.zip`;
   - `WSLRunner.put_file` → `unzip` в `{astra_home}/{astra_user}`;
   - `runner.start_exec(home, 'bash ./run_astra.sh ...')` (явный `bash`: у
     `run_astra.sh` нет shebang, без него под `timeout` он попадает в `/bin/sh`);
   - упаковка результатов (`zip -r race_data.zip dat lhcd`) и `runner.get_file`
     обратно в `workspace/races/{task.name}.zip`.
3. В архив дописываются `task.json` и `kernel.log`.
4. Логи ядра: `logs/kernel_{id}.log` + сообщения в очередь GUI.

## Конвенции кода

- **Модели** — pydantic `BaseModel`; соглашения: `from_file`, `get_dump`/`get_text`,
  `export_to_nml`, `model_dump_json`. Смотри соседние модели в `astra_box/models/`.
- **Ошибки/пути** — библиотека `returns` (`Result`/`Success`/`Failure`),
  проверка через `returns.pipeline.is_successful`. Не бросай исключения там,
  где соседний код возвращает `Result`.
- **Логирование** — `loguru` (в `astra_box/engine/`). Легаси на `logging` удалён
  в фазе 5.
- **Импорты** — абсолютные: `astra_box.*` (пакет `astra_box` лежит в `src/` и
  ставится editable).
- **UI** — Tkinter/ttk. Страница — в `gui/pages/`, вьюха — в `gui/views/`,
  график matplotlib — в `gui/plots/`. Регистрация типа модели → страница —
  `gui/window.py: show_FolderItem` (match по `model_kind`).
- **Не добавляй** новые внешние зависимости без обновления `pyproject.toml`
  и `uv.lock`.

## Известные баги и техдолг

Вынесены в каталог [`TODO/`](TODO/README.md): один файл = одна тема,
индекс со статусами — `TODO/README.md`, выполненные — в `TODO/done/`.
Правки в `TODO/` не требуют одобрения (см. «Правила для агента»).
При закрытии темы переноси файл в `TODO/done/` и обновляй индекс.

## Git

- Основная ветка — `main`; разработка — в `dev`.
- Версии помечаются тегами (`v0.3.1`); исторически — ветками `v.0.1.0`, `v.0.2.1`, `v.0.3.0`.
- Осмысленные коммиты; `CHANGELOG.md` ведётся на русском.
- `data/*` в git не хранится (см. `data/.gitignore`), кроме самого `.gitignore`.
- Не коммить `logs/`, `__pycache__/`, `*.log`, `.venv/`.
