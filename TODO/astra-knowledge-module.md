# Модуль знания о программе ASTRA (`astra.py`): собрать контракт в одном месте

Статус: `[~]` — этап 1 (свод констант в `astra.py`) сделан и проверен
(ручной GUI-прогон — ок); тема остаётся активной — планируется дальнейшее
развитие модуля. Смежная тема —
[`linux-native-runner.md`](linux-native-runner.md) (профили `WSL`/`Local`).

## Контекст

`src/astra_box/astra.py` объявлен «модулем, который знает всё о программе
ASTRA (фортрановский бинарник, который мы запускаем)», но фактически там
только `data_folder` (+ неиспользуемые `AstraProfile`/`ProfileList` и
мёртвый `basic_folder`). Остальное знание о контракте с ASTRA размазано
по коду строковыми литералами:

| Что (знание об ASTRA) | Где сейчас |
|---|---|
| Раскладка результатов `dat/`, `lhcd/...` | `astra.py: data_folder` (уже здесь) |
| Запуск: `bash ./run_astra.sh {user} {exp} {equ} {options}`, опции `pause`/`timeout`/`no_pause` | `engine/astra_job.py:75`, `script/run_astra.sh`, `tools/run_task.py` (`no_pause` по умолчанию) |
| Бинарник/сборка: `.exe/astra`, `Astra/.exe/Checklbu`, платформа `Intel-oneAPI`, `ifort`, `~/intel/oneapi/setvars.sh` | только `script/*.sh`, скилл FRTC_v8 и TODO; в Python-коде отсутствует |
| Обмен/архив: `race_data.zip`, `unzip -o race_data.zip`, `zip -r race_data.zip dat/lhcd`, `kernel.log` | `engine/astra_job.py:63,92,93,97,105` |
| Входная раскладка: `exp/…`, `equ/…`, `sbr/…`, `lhcd/parameters.nml`, `lhcd/spectrum.dat`, `frtc_model.json`, `spectrum_model.json`, `task.json` | `run/race_zip.py:68-109`, `models/frtc_model.py:158`, `models/spectrum_model.py:67`, `models/race_model.py:51,58,59` |
| Чтение результатов по именам: `lhcd/lhcd_time.dat`, `drivencurrent_time.dat`, `dc_result.dat`, `out/lcms.dat`, `spectrum.dat`, `full_spectrum.dat`, `kernel.log` | `models/race_model.py:110,111,132,320`, `gui/results/spectrum_tab_view.py:23,24,51`, `gui/pages/race_page.py:44` |
| Очистка профиля: `rm -f …` по папкам, `*.mod`, `sbr/*.f90` | `engine/runners/wsl.py: clear_work_folders` |

## Решения (согласовано с человеком)

1. **В `astra.py` — всё**, что относится к контракту с ASTRA, включая наши
   имена обмена (`race_data.zip`, `task.json`, `kernel.log`,
   `frtc_model.json`, `spectrum_model.json`). Разделы — комментариями.
2. **Плоские константы модуля** (`astra.RUN_SCRIPT`), не класс/датакласс.
3. **`run_astra.sh`** пока устанавливается в WSL-профиль руками; в репо
   лежит копия (`script/run_astra.sh`), они могут расходиться. Запомнить на
   будущее (см. «На будущее»).
4. **Дублирование со скиллом FRTC_v8** (`frtc-compile-check` знает `ifort`,
   `Checklbu`, порядок `sbr/`) — пока оставляем как есть.
5. **`AstraProfile`/`ProfileList`** (оживление pydantic-модели профиля
   `type: WSL|Local`) — отдельная тема (см. `linux-native-runner.md`), не
   в этой задаче. Мёртвый `basic_folder` не удаляем (решение человека).

## Предлагаемое содержимое `astra.py`

```python
"""Знание о программе ASTRA: раскладка результатов/входов, запуск, платформа."""

# 1. Раскладка результатов (как есть)
data_folder = {...}

# 2. Входы, которые ASTRA/FRTC читает из профиля
EXP_DIR = 'exp/' ; EQU_DIR = 'equ/' ; SBR_DIR = 'sbr/'
PARAMETERS_NML = 'lhcd/parameters.nml'
SPECTRUM_DAT = 'lhcd/spectrum.dat'

# 3. Запуск
RUN_SCRIPT = 'run_astra.sh'          # в {astra_home}, запускается явно через bash
RUN_OPTIONS = ('pause', 'timeout', 'no_pause')
DEFAULT_RUN_OPTION = 'no_pause'
ASTRA_EXE = '.exe/astra'             # внутри профиля {home}/{profile}

# 4. Сборка / платформа
PLATFORM = 'Intel-oneAPI'
COMPILER = 'ifort'
ENV_SETUP = '~/intel/oneapi/setvars.sh'
BUILD_SCRIPT = 'Astra/.exe/Checklbu' # компилирует sbr/ в порядке имени

# 5. Обмен/архив (наши имена, но часть контракта)
RACE_ZIP = 'race_data.zip'
TASK_JSON = 'task.json'
KERNEL_LOG = 'kernel.log'
FRTC_MODEL_JSON = 'frtc_model.json'
SPECTRUM_MODEL_JSON = 'spectrum_model.json'

# 6. Чистка профиля перед запуском
PROFILE_CLEAR_GLOBS = ('{v*,*.*}',)
MOD_GLOB = '*.mod'
SBR_GLOB = 'sbr/*.f90'

# 7. Профили установки (задел)
class AstraProfile(BaseModel): ...
```

(точные имена констант — по месту, это черновик).

## Затрагиваемые файлы

`run/race_zip.py`, `engine/astra_job.py`, `engine/runners/wsl.py`,
`models/RaceModel.py`, `models/FRTCModel.py`, `models/SpectrumModel_v2.py`,
`gui/RaceTab/SpectrumTabView.py`, `gui/Pages/RacePage.py`,
`tools/run_task.py` (дефолт `--options`), тесты (`test_astra_job.py`,
`test_wsl_runner.py`, `test_run_task.py` — строки-ожидания команд).

## Механика

1. **[x] Константы в `astra.py`** (разделы-комментарии): `DATA_DIR`/`LHCD_DIR`,
   `data_folder` (значения не изменились), `EXP_DIR`/`EQU_DIR`/`SBR_DIR`,
   `PARAMETERS_NML`, `SPECTRUM*_DAT`, `LHCD_TIME_DAT`/`DRIVEN_CURRENT_TIME_DAT`/
   `DC_RESULT_DAT`/`LCMS_DAT`/`RAY_TRACING_DAT`, `RUN_SCRIPT`/`RUN_OPTION_*`/
   `DEFAULT_RUN_OPTION`/`ASTRA_EXE`, `PLATFORM`/`COMPILER`/`ENV_SETUP`/
   `BUILD_SCRIPT`, `RACE_ZIP`/`TASK_JSON`/`TASK_LIST_JSON`/`KERNEL_LOG`/
   `FRTC_MODEL_JSON`/`SPECTRUM_MODEL_JSON`, `PROFILE_CLEAR_GLOB`/`MOD_GLOB`/
   `SBR_F90_GLOB`.
2. **[x] Литералы заменены на `astra.X`**: `run/race_zip.py`, `engine/astra_job.py`,
   `engine/runners/wsl.py`, `models/race_model.py`, `models/frtc_model.py`,
   `models/spectrum_model.py`, `gui/results/spectrum_tab_view.py`,
   `gui/pages/race_page.py`, `gui/pages/run_astra_page.py`, `tools/run_task.py`.
   Проверено сканом AST: строковых литералов путей/имён ASTRA вне `astra.py` — 0;
   значения `data_folder` совпадают с прежними.
3. **[x] Тесты:** существующие проходят без правок (`pytest tests` — 98 passed).
4. **[x] Доки:** `AGENTS.md` (описание `astra.py`), `CHANGELOG` [Unreleased].
5. **[x] Ручная проверка GUI** (`main.py` → Run) — работает (подтверждено).

## Дальнейшее развитие (тема остаётся активной)

- Константы, пока определённые только как знание (в коде не используются):
  `ASTRA_EXE`, `PLATFORM`, `COMPILER`, `ENV_SETUP`, `BUILD_SCRIPT`,
  `RUN_OPTIONS`, `RUN_OPTION_TIMEOUT` — задел для проверки сборки/компиляции,
  выбора платформы, подсказок и т.п.
- Оживить `AstraProfile`/`ProfileList` (pydantic-модель профиля с `type`:
  `WSL`/`Local`) — связано с `linux-native-runner.md`.
- Решить открытые вопросы выше (`RAY_TRACING_DAT`, ключ `TRAJECTROY`,
  опция `timeout` в `run_astra.sh`).
- `run_astra.sh` в две копии (репо / профиль WSL) — когда-то сделать репо
  источником.

## DoD

- В `src/`, `tools/` не осталось строковых литералов путей/имён ASTRA вне
  `astra.py` (кроме тестов-фикстур).
- `compileall`, `pytest tests`, `smoke_test.py` — зелёные; ручной GUI-прогон
  и `tools/run_task.py` работают как раньше (логика не меняется).

## Открытые вопросы

1. `models/frtc_model.py`: `get_dest_path()` возвращает `astra.RAY_TRACING_DAT`
   (`lhcd/ray_tracing.dat`) — вынесено в константу с пометкой «остаток
   удалённого RT-стека»; решить отдельно, мёртвое ли это.
2. Ключ `data_folder['TRAJECTROY']` — опечатка (исторически). Переименовать
   ключи словаря заодно (нужно проверить всех потребителей) или оставить.
3. Опция `timeout` в `run_astra.sh` (цикл на 60 с) — нами не используется
   (таймаут делаем через GNU `timeout`); оставить как константу или
   пометить устаревшей в комментарии.

## На будущее (запомнить)

- `run_astra.sh`: две копии (репо `script/run_astra.sh` и профиль в WSL)
  расходятся. Когда-нибудь сделать репо-версию источником и класть её в
  профиль при запуске (`put_file`) — сейчас ставится руками.
- Скилл FRTC_v8 `frtc-compile-check` дублирует знание о сборке (`ifort`,
  `Checklbu`, порядок `sbr/`) — сознательно оставляем.

## Связь

- [`done/cosmetic-refactor-snake-case.md`](done/cosmetic-refactor-snake-case.md) — шаг 2,
  переименование `Astra.py` → `astra.py`.
- [`linux-native-runner.md`](linux-native-runner.md) — `AstraProfile.type`
  (`WSL`/`Local`), профили.
