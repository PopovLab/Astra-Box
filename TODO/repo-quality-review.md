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

### Пересчёт после `ba0cb4c` (пакет `appdata`, ruff-baseline чист)

- `src`: 102 `.py`-файла, ~8 800 строк (всего с `tools`/`tests` — 116 / ~10 100).
- Тесты: 12 файлов, 107 тестов, ~2 с (`107 passed`).
- `print(` в `src`: **315** (было 314 по той же метрике — все вхождения
  `print(`; число по сути не изменилось: baseline-чистка ruff правила
  `E4/E7/E9/F` принты не трогало, перенос `appdata` и рефакторы их не убавили;
  якорный подсчёт `^\s*print\(` даёт 251 — это другая метрика, не смешивать);
  `bare except:` — **0**; `pass` — **20**; TODO/FIXME — **5**, но это ссылки на
  `TODO/`-файлы в docstring/комментариях (напр. «шаг 4 — перенести в тесты»),
  не живой долг в коде — метрика «1» в старом блоке это не различала.
- `ruff check src tools tests main.py` → **`All checks passed!`** (дефолтные
  правила; baseline-чистка завершена в `2dc32d8`).
- Крупнейшие файлы (топ-10 по строкам): `gui/plots/spectrum_plot.py` 539,
  `gui/plots/trajectory_plot_v2.py` 485, `models/race_model.py` 296,
  `gui/views/scalar_vars_view.py` 258, `workspace/layers.py` 258,
  `gui/views/spectrum_view.py` 247, `gui/plots/maxwell_plot.py` 241,
  `gui/plots/trajectory_plot.py` 236, `gui/results/race_view.py` 208,
  `gui/results/equilibrium_tab_view.py` 200. Из топа ушли `compat.py` (242→вне
  топа) и `maxwell_plot`/`trajectory_plot` усохли; `spectrum_plot` −81 строка.
- CI: checkout v7 + setup-uv v10.4.2, Node 24 (`43e0f3c`); workflow триггер
  после включения Actions (`b903248`). `mypy`/`pre-commit` по-прежнему нет.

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
- **Тесты:** 107 headless-тестов за ~2 с (12 файлов), покрывают workspace, модели,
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
  - ~~`ComboBox`~~ — устранено: дубль-заглушка удалена вместе с мёртвым
    `gui/widgets/widgets.py` (`duplicate-classes.md`, п. 4); живой —
    `gui/widgets/combo_box.py`;
  - ~~`InfoPanel`~~ — устранено: один в `pages/info_panel.py` (`InfoPanel(master, task)`),
    копия из `pages/task_page.py` удалена (`duplicate-classes.md`, п. 3);
  - ~~`Navigator`~~ — устранено: GUI-дубли удалены; `CrosshairToolbar` в
    `plots/vertical_toolbar.py` (для `SpectrumChart`), `ZimPlot` — обычный
    `NavigationToolbar2Tk`; остался только доменный `workspace/navigator.py`
    (`duplicate-classes.md`, п. 5);
  - ~~`TabViewBasic`~~ — устранено: общий класс в `gui/widgets/tab_view_basic.py`
    (см. [`duplicate-classes.md`](duplicate-classes.md), п. 2);
  - ~~`TrajectoryPlotOptionWindows`~~ — устранено: общий в
    `plots/trajectory_plot_options.py`, v1/v2 передают свой список чекбоксов
    (`duplicate-classes.md`, п. 6);
  - ~~`VerticalNavigationToolbar2Tk`~~ — устранено: живёт в
    `plots/vertical_toolbar.py`, дубль из `spectrum_plot.py` удалён
    (`duplicate-classes.md`, п. 1).
- Крупные файлы (>250 строк, пересчёт после `ba0cb4c`): `spectrum_plot.py` 539,
  `trajectory_plot_v2.py` 485, `race_model.py` 296, `scalar_vars_view.py` 258,
  `layers.py` 258, `spectrum_view.py` 247, `maxwell_plot.py` 241,
  `trajectory_plot.py` 236. Из старого списка выпали `race_view.py` (208) и
  `compat.py` (192) — ниже порога; в топ-10 вошёл `gui/results/equilibrium_tab_view.py` (200).
- `bare except:` вычищены (0 осталось, было 7 — заменены на конкретные
  исключения в baseline-чистке); остаётся 20 `pass` в `src` — места, где код
  намеренно пустой (часть — заглушки GUI-колбэков), плюс `print` вместо логгера.

### 3. ~~Конфиг и пути зависят от cwd~~ (пути исправлены); дубли дефолтов

- Сделано: `astra_box/appdata/paths.py` (`repo_root()`, `data_dir()`, `images_dir()`;
  env-override `ASTRA_BOX_DATA_DIR`) — `config.py`, `history.py`, `geo.ini`
  (`window.py`), `Images` (`image_button.py`), `pyproject.toml` (`get_version`)
  больше не зависят от cwd; chdir-хак из `run_task.py` удалён.
- Прогресс: `paths`/`config`/`history` переехали из корня пакета в пакет
  `astra_box/appdata` (`ba0cb4c`); chdir-хак из `run_task.py` удалён (уже было);
  неиспользуемые импорты `main.py` закрыты (`done/main-py-unused-imports.md`,
  `d617310`).
- Осталось: дефолты профилей ASTRA продублированы в трёх местах: `appdata/config.py`
  (`__instance`), `models/astra_profiles.py` (`default()`), `astra.py`
  (`AstraProfile`). Профили — сырые dict без валидации (`KeyError` при
  опечатке), поле `dest` мёртвое.
- Осталось: глобал `__instance` в `appdata/config.py` (мутабельное состояние
  модуля) — переезд в пакет состояние не убрал.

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
- (новое, `TODO/astra-no-display.md`, `[ ]`) В headless-прогоне
  (`WSLRunner.run_headless`) WSL наследует `DISPLAY=:0`, и ASTRA открывает
  X-окно по ходу расчёта. Простое снятие `DISPLAY` не годится: ASTRA слинкована
  с X11 (`astrarc`: `setenv XLBR -lX11`) — без X-сервера падает на этапе
  отрисовки (`XIO: fatal IO error 25`); окно корректно закрывается при
  завершении/убийстве (SIGTERM от `timeout`), но это нежелательный побочный
  эффект для CLI/агентских запусков. Нужен штатный «безграфический» режим
  средствами самой ASTRA (ключ/параметр/env), fallback — Xvfb. Считается в
  приоритет 6 / `linux-native-runner` (headless-графика, не раннер).

### 6. Модели/данные: побочные эффекты и молчаливые фолбеки

- `Task` печатает дату в `default_factory` (`datetime_now()` → `print`),
  `Task.load` при ошибке молча возвращает пустую задачу.
- `models/race_model.py`: открытие results-архива — не «без guard вообще», а
  непоследовательно (см. [zip-guard-race-results.md](zip-guard-race-results.md), `[ ]`):
  `load_model_data` (~строка 44, `zipfile.Path(...)`) не охраняется вовсе —
  отсутствующий/битый/не-zip файл кидает сырой `BadZipFile`/`FileNotFoundError` из
  `RaceModel.load` (краш при открытии битых результатов вместо внятной ошибки);
  `read_comment` уже с guard (`BadZipFile`/`OSError`/`UnicodeDecodeError` → `'no comment'`);
  `read_csv`/`read_exec_time`/`read_dat`/`get_driven_current`/`get_time_series` — bare
  `except Exception` + `print` + молчаливый фолбек (`None`/`{}`); `read_dat_no_header` —
  `@safe` (`Result`), правильный контракт есть, но применён непоследовательно;
  `write_comment` (append) без охраны. Плюс `run/race_zip.py:13 get_exception_traceback`
  печатает в stdout (5+ печатей) вместо логгера.
- (новое, `TODO/spectrum-export-to-text.md`, `[ ]`) `models/spectrum_model.py`:
  `SpectrumModel.export_to_text` **не возвращает результат в ветке успеха**
  (→ `None`: замечено как ruff `F841` при baseline-чистке, логику не чинили),
  двойная конвертация (`bind` уже применяет `spectrum_data_to_text`, повторный
  вызов на `unwrap()` упадёт `KeyError`/`TypeError`), `UnboundLocalError` при
  `self.spectrum is None` (`print(res)` до ветвлений). Метод сейчас нигде не
  вызывается (мёртвый код; рабочий паттерн — `run/race_zip.py:100-105`), поэтому баг
  не проявляется — сломается при первом же вызове из GUI/экспорта.
  Кандидат №1 для приоритета 5 (`print` → логгер: здесь `print('SpectrumModel.export_to_text')`).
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
2. **~~Пути/конфиг~~ (пути — сделано, `appdata` — пакет):** один хелпер
   `paths.data_dir()` (без cwd-зависимости); `paths`/`config`/`history` — пакет
   `astra_box/appdata` (`ba0cb4c`); осталось — профили как pydantic-модель с
   валидацией (заодно оживить `AstraProfile`/`type: WSL|Local`), убрать дубли
   дефолтов и глобал `__instance`.
3. **Дочистить `core-kernel-refactor`:** шаг 3 (отмена + Terminate), шаг 4
   (`_run_test` в тесты, `print` в engine, P6), шаг 5 (P3-опрос очереди).
4. **Чистка дублей и мёртвого кода:** дубли классов устранены (6/6, см.
   [`duplicate-classes.md`](duplicate-classes.md)); остались `basic_folder`,
   `dest`, `ray_tracing.dat`.
5. **Постепенно `print` → логгер** (`bare except` уже 0; осталось ~315 `print`
   по метрике обзора — все вхождения `print(` в `src`, число не двигалось с
   v0.3.5+). Конкретные кандидаты: `models/spectrum_model.py:export_to_text`
   (`print('SpectrumModel.export_to_text')` + баг из
   `spectrum-export-to-text.md`), затем `models/race_model.py`, `run/race_zip.py`
   (одна работа: zip-guard — единый контракт открытия архива, убрать bare
   `except Exception`+`print` в read-путях, `write_comment` под охрану;
   [`zip-guard-race-results.md`](zip-guard-race-results.md), `[ ]`), `frtc_model.py`;
   `Task.default_factory` (`datetime_now()` → `print`).
6. **`linux-native-runner` (LocalRunner)** и развитие `astra.py`.
7. **Разбиение крупных файлов** (`spectrum_plot.py`, `trajectory_plot_v2.py`,
   `race_model.py`, `layers.py`) — по возможности вместе с правками в них.

## Связь

- [`done/cosmetic-refactor-snake-case.md`](done/cosmetic-refactor-snake-case.md),
- [`core-kernel-refactor.md`](core-kernel-refactor.md),
- [`linux-native-runner.md`](linux-native-runner.md),
- [`astra-knowledge-module.md`](astra-knowledge-module.md) — stage 1 done
  (`23ff4ca`), консолидация контрактных констант ASTRA в `astra.py` (`f9bb05f`);
  тема остаётся открытой.
- [`agent-integration.md`](agent-integration.md),
- [`astra-no-display.md`](astra-no-display.md) — headless X-окно ASTRA
  (раздел 5, приоритет 6),
- [`spectrum-export-to-text.md`](spectrum-export-to-text.md) — баг
  `export_to_text` (раздел 6, приоритет 5),
- [`zip-guard-race-results.md`](zip-guard-race-results.md) — валидация
  results-архива: единый контракт открытия в `models/race_model.py` +
  `run/race_zip.py` (раздел 6, приоритет 5);
- [`done/headless-run-cli.md`](done/headless-run-cli.md),
- [`done/main-py-unused-imports.md`](done/main-py-unused-imports.md),
- [`done/legacy-duplicate-modules.md`](done/legacy-duplicate-modules.md).
