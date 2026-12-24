# Обзор качества репозитория (заметка)

Статус: `[ ]` — заметка; пункты работы будут оформлены отдельно.

## Метрики (на момент обзора, v0.3.5+)

- `src/astra_box`: 100 `.py`-файлов, ~10 400 строк.
- Тесты: 11 файлов, 98 тестов, ~2 с (headless, без GUI/WSL).
- `print(` в `src`: **314**; `bare except:` — **0** (вычищены ruff-чисткой); `pass` — **20**;
  TODO/FIXME-комментариев — 1 (весь техдолг вынесен в `TODO/`).
- Крупнейшие файлы: `gui/plots/spectrum_plot.py` 620, `gui/plots/trajectory_plot_v2.py`
  561, `models/race_model.py` 324, `workspace/layers.py` 311,
  `gui/views/scalar_vars_view.py` 294, `gui/views/spectrum_view.py` 290,
  `gui/plots/trajectory_plot.py` 269, `gui/plots/maxwell_plot.py` 265,
  `gui/results/race_view.py` 252, `workspace/compat.py` 242.
- CI/линтеры: **есть** `.github/workflows/ci.yml` (`windows-latest`:
  `compileall` + `smoke_test.py` + `pytest` + `ruff check`) и `[tool.ruff]`
  в `pyproject.toml` (дефолтные `E4/E7/E9/F`); `mypy`/`pre-commit` пока нет.

## Общая оценка

Для научного десктоп-приложения база крепкая: слои разделены не на бумаге,
есть быстрые headless-тесты, дисциплина документации (AGENTS/TODO/CHANGELOG).
Основной техдолг — «наследуемая» часть GUI/models (дубли, `print`, крупные
файлы) и отсутствие автоматических проверок качества (CI/lint).

## Сильные стороны

- **Архитектурный каркас:** один пакет `astra_box` с ясными слоями
  (`workspace`, `models`, `common`, `engine`, `gui`), `astra.py` — единое
  знание о программе ASTRA, раннер за интерфейсом (`WSLRunner`, задел под
  `LocalRunner`).
- **Тесты:** 98 headless-тестов за ~2 с, покрывают workspace, модели,
  `Job`/`Kernel`/`AstraJob`, `run_headless`, CLI, конфиг; WSL мокается —
  не требуют ни дисплея, ни WSL.
- **Документация и процесс:** `AGENTS.md` (карта, DoD, конвенции), `TODO/`
  с индексом/статусами/историей, `CHANGELOG` по версиям, скиллы в FRTC_v8.
- **Реальное разделение слоёв:** `Job` ничего не знает про ASTRA, `AstraJob` —
  про Tk/потоки; CLI (`tools/run_task.py`) работает без GUI.
- **Воспроизводимость:** `uv.lock`, `pyproject.toml`, `compileall` + smoke +
  pytest в DoD.

## Слабые места

### 1. ~~Нет CI и линтеров~~ (сделано: CI + `ruff`)

- ~~Нет `.github/`, `ruff`/`flake8`/`mypy`/`pre-commit`; всё качество держится
  на ручном прогоне DoD.~~
- Сделано: `.github/workflows/ci.yml` (`windows-latest`, `uv sync` →
  `compileall` → `smoke_test.py` → `pytest` → `ruff check`), `ruff` в
  dev-зависимостях и `[tool.ruff]` (`select = ["E4", "E7", "E9", "F"]`),
  baseline-чистка (300 замечаний: 217 автофиксом, 79 вручную; 7 `bare except`
  заменены на конкретные исключения).
- Что осталось: `mypy`/`pre-commit` (не входили в приоритет 1), расширение
  набора правил `ruff` и `print` → логгер — см. п. 5 приоритетов.

### 2. Наследие GUI/models: дубли и крупные файлы

- Дубли классов:
  - `ComboBox` — `widgets/combo_box.py` и `widgets/widgets.py`;
  - `InfoPanel` — `pages/info_panel.py` и `pages/task_page.py`;
  - `Navigator` — `workspace/navigator.py`, `plots/spectrum_plot.py`,
    `views/extra_race_view.py`;
  - `TabViewBasic` — `results/tab_view_basic.py` и `views/scalar_vars_view.py`;
  - `TrajectoryPlotOptionWindows` — `plots/trajectory_plot.py` и
    `plots/trajectory_plot_v2.py`;
  - `VerticalNavigationToolbar2Tk` — `plots/vertical_toolbar.py` и
    `plots/spectrum_plot.py`.
- Крупные файлы (>250 строк): `spectrum_plot.py`, `trajectory_plot_v2.py`,
  `race_model.py`, `layers.py`, `scalar_vars_view.py`, `spectrum_view.py`,
  `trajectory_plot.py`, `maxwell_plot.py`, `race_view.py`, `compat.py`.
- 7 `bare except:` и 19 `pass` в `src` — ошибки глотаются молча
  (`except: return None`), плюс `print` вместо логгера.

### 3. ~~Конфиг и пути зависят от cwd~~ (пути исправлены); дубли дефолтов

- Сделано: `astra_box/appdata/paths.py` (`repo_root()`, `data_dir()`, `images_dir()`;
  env-override `ASTRA_BOX_DATA_DIR`) — `config.py`, `history.py`, `geo.ini`
  (`window.py`), `Images` (`image_button.py`), `pyproject.toml` (`get_version`)
  больше не зависят от cwd; chdir-хак из `run_task.py` удалён.
- Осталось: дефолты профилей ASTRA продублированы в трёх местах: `config.py`
  (`__instance`), `models/astra_profiles.py` (`default()`), `astra.py`
  (`AstraProfile`). Профили — сырые dict без валидации (`KeyError` при
  опечатке), поле `dest` мёртвое.
- Осталось: глобал `__instance` в `config.py` (мутабельное состояние модуля).

### 4. Незакрытые шаги `core-kernel-refactor` (P2/P3/P5/P6)

- Нет отмены расчёта: `Job.stop()` ставит флаг, но `AstraJob` его не
  проверяет; кнопка **Terminate** в GUI «не работает» (честно написано в
  диалоге); в headless есть таймаут, в GUI — нет.
- `RunAstraPage.process_msg_queues` перезапускает `after(100, ...)` при каждом
  старте — лишние таймеры (P3).
- `Kernel._run_test` остался как демо-метод (перенос в тесты — шаг 4),
  `is_running` без блокировки (P6).

### 5. Платформенная привязка к Windows/WSL

- `engine/runners/wsl.py`: `windll`, `wsl wslpath`, UNC-пути, `start wsl`;
  GUI: `os.system('start notepad ...')`, `os.startfile`
  (`gui/pages/run_astra_page.py`, `gui/window.py`). План Ubuntu есть
  (`TODO/linux-native-runner.md`), но пока это единственная ОС.
- Синхронизация GUI-пути держится на наследовании пайпов от `start wsl` —
  работает, но хрупко.

### 6. Модели/данные: побочные эффекты и молчаливые фолбеки

- `Task` печатает дату в `default_factory` (`datetime_now()` → `print`),
  `Task.load` при ошибке молча возвращает пустую задачу.
- `models/race_model.py` открывает произвольный zip без обработки
  повреждённого архива; `race_zip.get_exception_traceback` печатает в stdout.
- Pydantic-предупреждения (10 шт.) из-за `Field(..., unit=...)` — уедут в
  Pydantic V3.

### 7. Нет типизации/контрактов на границах

- Аннотации есть в новом коде (`engine/`, `workspace/`), но в GUI/models —
  частично; протоколов «модель ↔ вьюха» нет, связь через duck-typing и
  `hasattr(model, 'exp_model')` (в `gui/pages/race_page.py`).
- Нет `py.typed`/mypy — регрессии по типам ловятся только тестами.

## Приоритеты (предварительно)

1. **~~CI + `ruff`~~** — сделано (`.github/workflows/ci.yml`: `compileall` +
   smoke + pytest + ruff на `windows-latest`; дефолтные правила `E4/E7/E9/F`).
2. **~~Пути/конфиг~~ (пути — сделано):** один хелпер `paths.data_dir()` (без
   cwd-зависимости); осталось — профили как pydantic-модель с валидацией
   (заодно оживить `AstraProfile`/`type: WSL|Local`), убрать дубли дефолтов.
3. **Дочистить `core-kernel-refactor`:** шаг 3 (отмена + Terminate), шаг 4
   (`_run_test` в тесты, `print` в engine, P6), шаг 5 (P3-опрос очереди).
4. **Чистка дублей и мёртвого кода:** `ComboBox`, `VerticalNavigationToolbar2Tk`,
   `Navigator`, `TabViewBasic`; `basic_folder`, `dest`, `ray_tracing.dat`.
5. **Постепенно `print` → логгер** (сначала `models/race_model.py`,
   `race_zip.py`, `frtc_model.py`) и замена `bare except` на конкретные
   исключения + лог.
6. **`linux-native-runner` (LocalRunner)** и развитие `astra.py`.
7. **Разбиение крупных файлов** (`spectrum_plot.py`, `trajectory_plot_v2.py`,
   `race_model.py`, `layers.py`) — по возможности вместе с правками в них.

## Связь

- [`done/cosmetic-refactor-snake-case.md`](done/cosmetic-refactor-snake-case.md),
- [`core-kernel-refactor.md`](core-kernel-refactor.md),
- [`linux-native-runner.md`](linux-native-runner.md),
- [`astra-knowledge-module.md`](astra-knowledge-module.md),
- [`agent-integration.md`](agent-integration.md).
