# Changelog for Astra-Box

## [Unreleased]

## [0.4.0] - 2026-12-25

### Added

- CI на GitHub Actions (`.github/workflows/ci.yml`, `windows-latest`):
  `uv sync --frozen` → `compileall` → `tools/smoke_test.py` → `pytest` →
  `ruff check`; `ruff` в dev-группе и `[tool.ruff]` в `pyproject.toml`
  (дефолтные `E4/E7/E9/F`, baseline-чистка: неиспользуемые импорты, `bare except` →
  конкретные исключения и т.п.); те же 4 шага добавлены в DoD `AGENTS.md`
- пакет `astra_box.appdata`: `paths.py` (пути к `data/`/`Images`/`pyproject.toml`
  считаются от корня репозитория, не от cwd; env-override `ASTRA_BOX_DATA_DIR`),
  `config.py`, `history.py`; `config.save()`/`history.add_new()` создают `data/`;
  из `tools/run_task.py` удалён chdir-хак
- пакет `astra_box.run`: `task.py` (`Task`/`TaskList`) и `race_zip.py`
  (сборка `race_data.zip`)
- `gui/plots/trajectory_plot_options.py` — общее окно настроек для графиков
  траекторий v1/v2 (`TrajectoryPlotOptionWindows`, `CheckButtun`)
- `gui/plots/vertical_toolbar.py`: `CrosshairToolbar` — вертикальный тулбар с
  хуком `on_cross` (для `SpectrumChart`)
- индикация «Загрузка данных…» при чтении траекторий из архива (при открытии
  вкладки Trajectory и при переключении момента времени)
- `tests/test_paths.py` (cwd-независимость путей, env-override, создание
  каталога данных; всего 107 тестов)

### Changed

- косметический рефакторинг структуры пакета (`snake_case`):
  - слой workspace выделен в подпакет `astra_box.workspace`: `navigator.py`,
    `layers.py` (было `workspace_layers.py`), `compat.py` (было
    `workspace_compat.py`);
  - модули настроек/данных (`config`, `history`, новый `paths`) — в
    `astra_box.appdata`; задание и сборка архива (`task`, `race_zip`) — в
    `astra_box.run`; `Astra.py`→`astra.py`, `RaceZip.py`→`race_zip.py`,
    `Task.py`→`task.py` и т.д.;
  - `models/` — все модули в snake_case (`exp_model.py`, `frtc_model.py`,
    `spectrum_model.py` вместо `SpectrumModel_v2.py` и т.д.);
  - `gui/` — `app.py`, `window.py` + подпакеты `widgets/`, `pages/`, `views/`,
    `plots/`, `results/` (бывший `RaceTab`), `dialogs/`; все модули в snake_case
- знание о программе ASTRA собрано в `astra.py` плоскими константами
  (раскладка результатов/входов, имя скрипта запуска и опции, бинарники,
  платформа/компилятор, имена файлов обмена/архива, очистка профиля);
  строковые литералы убраны из `race_zip`, `engine/astra_job`, раннера WSL,
  `models` и GUI
- устранены дубли классов в GUI: `InfoPanel` (один в `gui/pages/info_panel.py`,
  `(master, task)`), `TabViewBasic` (общий в `gui/widgets/tab_view_basic.py`),
  `ComboBox`/`VerticalNavigationToolbar2Tk`, `Navigator` (GUI-дубли заменены на
  `CrosshairToolbar` и обычный `NavigationToolbar2Tk`),
  `TrajectoryPlotOptionWindows`; удалён мёртвый `gui/widgets/widgets.py`
- `TrajectoryPlot_v2` — рефакторинг отрисовки: единый `divider`, общий
  `_draw_ray_collection`, объединённые `draw_power_density*`, `PLOT_FLAGS`,
  `draw_trajctory`→`draw_trajectory`, убран отладочный `print`
- `AGENTS.md`: карта кода (appdata/run), DoD с `ruff`, актуальные ссылки на
  модули

### Fixed

- `ExtraRaceView` (`make_extra`): `np.row_stack` удалён в NumPy 2.0 →
  `np.vstack` (падало при клике по кнопке профиля)
- `TrajectoryPlot_v2.draw_graphics`: двойное добавление сегментов (лучи
  рисовались дважды, цвета не совпадали с линиями)
- быстродействие `TrajectoryPlot_v2` при большом числе лучей: батчинг
  маркеров (2 коллекции вместо `2 × N` лучей), numpy-кэш лучей на момент
  времени, debounce перерисовки слайдеров (60 ms, `after`/`after_cancel`),
  схлопывание промежуточных выборов момента при загрузке; полный redraw
  на тестовом архиве (693 луча) ~1.47 s → ~0.32 s (замеры — в
  `TODO/trajectory-v2-performance.md`)

## [0.3.5] - 2026-12-24

### Added

- headless-запуск расчёта из командной строки: `tools/run_task.py`
  (`--workspace`, `--exp/--equ/--frtc/--spectrum/--profile`, `--name`,
  `--options`, `--timeout`; недостающие поля берутся из `races/last_task`;
  коды возврата 0/124/1, лог в stdout и `logs/run_task_<name>.log`)
- `WSLRunner.run_headless`: запуск `wsl --cd ...` без окна, стриминг
  stdout/stderr в лог, явное ожидание и return code; опциональный таймаут
  `timeout -k 10 <secs>` (rc=124 — таймаут, архив собирается с частичными
  результатами)
- таймаут расчёта по умолчанию в `data/config.json` — блок
  `"Run": {"timeout": 600}` (10 минут), `Config.get_run_timeout()`
- `astra_box/engine/job.py`: `Job` — поток + отмена + очередь сообщений +
  управление обработчиками loguru
- headless-тесты: `test_job.py`, `test_kernel.py`, `test_wsl_runner.py`,
  `test_config.py`, `test_run_task.py`, `test_astra_job.py` (всего 98 тестов)

### Changed

- структура пакетов: `core/` перенесён в `src/astra_box/engine/` (`job.py`,
  `kernel.py`, `astra_job.py`, `runners/wsl.py`); `AstraBox/` объединён с
  `astra_box` (`astra_box/models/`, `astra_box/gui/`, доменные модули
  `Task.py`, `Config.py`, `RaceZip.py`, `History.py`, `Astra.py`);
  `common/wsl.py` → `common/wsl_discovery.py`; в `pyproject.toml` остался один
  пакет `src/astra_box`
- `Kernel` (`engine/kernel.py`) — тонкая GUI-обёртка над `Job`; оркестрация
  расчёта вынесена в `AstraJob` (`engine/astra_job.py`, без Tk)
- `run_astra.sh` запускается явно через `bash` (у скрипта нет shebang, под
  `timeout` он попадал в `/bin/sh` и не находил `source`/`ifort`)

### Fixed

- утечка глобальных обработчиков loguru и перекрёстное загрязнение
  `logs/kernel_N.log` между запусками: обработчики создаются в `start()`,
  фильтруются по id и снимаются в `finally`
- не-ASCII вывод процессов WSL больше не ломает стриминг (utf-8 с
  `errors="replace"`)
- убран неиспользуемый импорт `tkinter` из модели спектра — `import`
  headless-инструментов больше не тянет GUI

## [0.3.4] - 2026-11-30

### Changed

- окружение переведено на Python 3.14: `requires-python = ">=3.14"` в
  `pyproject.toml`/`uv.lock`, добавлен `.python-version` (3.14); `.venv`
  пересоздан на CPython 3.14.7

## [0.3.3] - 2026-11-30

### Removed

- удалён устаревший стек ray tracing: `RTModel`, `SpectrumModel_v1`,
  `SpectrumView_v1`, `RayTracingPage`, `RTResultPlot`, вкладки RT в просмотре
  результатов; из `Task` убрано поле `rt`, из workspace — слой `ray_tracing`
- архивы результатов старого формата (v1) больше не открываются

### Changed

- packaging: `astra_box` включён в editable-установку
  (`[tool.hatch.build.targets.wheel] packages` в `pyproject.toml`);
  убран bootstrap `src` из `sys.path` в `main.py`/`tools/smoke_test.py`

## [0.3.2] - 2026-11-28

### Fixed

- вертикальный тулбар графиков обрезался на matplotlib 3.11
  (фрейм тулбара фиксирует высоту 50 px); возвращён авто-размер

### Changed

- обновлены зависимости (`uv lock --upgrade`): numpy 2.5, matplotlib 3.11,
  pandas 2.3, pydantic 2.14, returns 0.30 и др.

### Added

- headless-тесты `tests/` (pytest) и шаг pytest в DoD (`AGENTS.md`)
- `uv.lock` добавлен в git

## [0.3.1] - 2026-11-27

### Added

- подготовка репозитория к работе с ИИ-агентом: `AGENTS.md` с картой проекта,
  конвенциями и правилами; headless smoke-тест `tools/smoke_test.py`

### Fixed

- добавлен отсутствовавший `import os` в `AstraBox/Window.py`
- убран `SyntaxWarning` в устаревшем модуле `AstraBox/WSL.py`

### Changed

- помечены как устаревшие `AstraBox/Kernel.py` и `AstraBox/WSL.py`
  (актуальная реализация — `core/kernel.py`, `core/wsl.py`)

## [0.3.0] - 2026-03-31

### Added

- использую отдельный поток для запуска ASTRA
- рефакториг модулей WorkSpace, Kernel и WSL
- рефакторинг класса App. Скрываю главное окно и искользую новое окно Toplevel для главного окна

### Fixed


## [0.2.5] - 2026-03-31

### Fixed

- рефакторинг класса workspace
- сделал обработку ошибки при отсутствии папки workaspace


## [0.2.4] - 2026-01-22

### Added

- начал делать рисование равновесия плазмы
- сделел обрезание спектров по нижней границе для Scatter и 2D спектров
- сделал оконное прорежевание двемерных спектров. 
- теперь использую формат nml 
- пофискил перехват ошибок при считывании неправильного спектра

## [0.2.3] - 2025-12-22

### Added

- новые опции max_number_of_traj  and max_size_of_traj 
- сделал новую обработку исключений при подготовке расчета, теперь они пишутся в лог
- сделал сворачивающиеся папки
- show_power_density2 - цвет - равен мощности луча
- добавил обработку исключений при считывании спектров

### Fixed

- починил чтение нового спектра в ScatterSpectrumView
- поправил ширину ScatterPlot3D

### Removed

- ## [0.2.1] - 2024-11-6
  
  Версия заморожена в ветке v0.2.1.

### Added

- добавил changelog.md
- добавил новые опции в конфигурацию frtc
- показываю README при открытии workspace

### Fixed

- исправил какой-то критический баг из версии v0.2.0

## [0.2.0] - 2024-10

### Added

- новая версия рабочего пространства для FRTC-v6
- обмен параметрами с кодом FRTC с помощью файла parameters.nml
- frtc - для хранения файлов с параметрами frtc
- spectrum - для спектров
- spectrumdata собственно для данных спектра

### Removed

- удален запуска из FRTC-v5. Только просмотр уже созданых архивов

## [0.1.0] - 2024-09

Версия заморожена в ветке v0.1.0.
В ней оставлена возможность запуска для FRTC-v5

## [x.y.z] - 2022-2024

Досторическая версия. Собственно поиск концеппции приложения

### Added

- создание базового функцианала.
- запуск и взаимодействие с ASTRA под WSL

### Fixed

- отказ от неправильных решений.
