# Zip-guard: открытие results-архива без валидации (`RaceModel`/`race_zip`)

Статус: `[ ]` — не начато. Вылезло из `TODO/repo-quality-review.md` (раздел 6,
«`models/race_model.py` открывает произвольный zip без обработки повреждённого
архива») — по факту состояние тоньше, чем «нет guard»: часть мест охраняется,
часть глотает всё молча с `print`, одно место (`load_model_data`) не охраняется
вовсе. Отсюда задача — единый контракт открытия, а не «добавить except».

## Контекст

`src/astra_box/models/race_model.py` читает results-архив (`workspace/races/*.zip`,
v2/v3 формат) в ~15 местах через `zipfile.ZipFile(self.race_zip_file)` /
`zipfile.Path(self.race_zip_file)`. `src/astra_box/run/race_zip.py` — сборка
архива (запись), там же `get_exception_traceback` (печатает в stdout).

Что есть по факту (после `ba0cb4c`, snake_case-рефактор уже переехал `race_zip.py`
в `run/`):

1. **`load_model_data()` (строка ~44) — не охраняется вообще.**
   `zipfile.Path(self.race_zip_file)` → `.exists()` на не-zip/битом/отсутствующем
   файле кидает сырой `BadZipFile`/`FileNotFoundError` из `RaceModel.load`.
   Это путь «пользователь открыл битые результаты» — краш, не понятная ошибка.
   Внутри того же блока `FRTCModel.from_file` / `SpectrumModel.from_file` /
   `ExpModel.from_file` / `Task.load_from_file` — тоже без охраны.
2. **`read_comment` — guard уже есть** (`except (zipfile.BadZipFile, OSError,
   UnicodeDecodeError)` → `'no comment'`). Паттерн существует, но разрозненно.
3. **`read_csv` / `read_exec_time` / `read_dat` / `get_driven_current` /
   `get_time_series` — bare `except Exception` + `print(error)` + молчаливый
   фолбек** (`None` / `{}` / пустые серии). Ошибка проглатывается с `print` в
   stdout: пустой график вместо «не смог прочитать dat/XIO».
4. **`read_dat_no_header` — `@safe` (returns `Result`)** — правильный контракт
   уже живёт в том же файле, но применён непоследовательно (см. п. 3).
5. **`write_comment` (append-режим, строка ~82)** — без охраны: запись комментария
   в отсутствующий/битый архив кидает исключение.
6. **`run/race_zip.py:13 get_exception_traceback`** — печатает сам (`print(len(frames))`,
   `print('create_race_zip')`, `print(res)` в 22/38/50/99/105) вместо логгера;
   печать ошибок сборки архива уходит в stdout, не в `logs/kernel_*.log`.

Смежный баг (отдельная тема, не дублировать): `SpectrumModel.export_to_text`
без `return` и с двойной конвертацией — `TODO/spectrum-export-to-text.md`; рабочий
паттерн экспорта `spectrum.dat` — `run/race_zip.py:100-105`.

## Задачи

- [ ] Единый вход в архив: helper `_open_race_zip(path)` (context manager или
      `Result[ZipFile, Error]`) в `models/race_model.py`; все ~15 мест перевести
      на него, дубли `zipfile.ZipFile(self.race_zip_file)` убрать.
- [ ] `RaceModel.load` / `load_model_data`: не-zip / отсутствующий / обрезанный
      zip не кидает сырой exception в GUI — контракт как у `@safe`-метода рядом
      (`read_dat_no_header`), фолбек явный (см. открытые вопросы).
- [ ] `read_csv`/`read_exec_time`/`read_dat`/`get_driven_current`/`get_time_series`:
      заменить bare `except Exception` + `print` на конкретные исключения + логгер
      (или `Result`); решить, где пустой фолбек уместен (серии графиков) vs где
      ошибка должна подняться (открытие файла в `load`).
- [ ] `write_comment`: guard + понятная ошибка при записи в битый архив.
- [ ] `get_exception_traceback`: не печатать сам (логгер `engine`-стиля или одна
      точка печати у вызывающего), `print` в stdout убрать.
- [ ] Headless-тесты (не требуют GUI/WSL): нет файла / не-zip (текстовый файл с
      расширением .zip) / обрезанный zip (первые N байт валидного) → поведение
      по контракту; плюс тест «битый архив в `races/` — GUI-страница результатов
      показывает ошибку, не traceback» (GUI-часть — ручная проверка, headless не
      покрывает `gui/`).

## DoD (черновик)

- Открытие битых/отсутствующих results из `races/` не роняет приложение ни в
  headless (`tools/run_task.py`), ни в GUI (страница результатов) — внятное
  сообщение вместо traceback.
- `ruff check` чист (убираемые `print` в `race_model.py`/`race_zip.py` не
  возвращаются; `F841`-класс не появляется).
- `print(`-счёт по метрике обзора (`src`) меньше на число убранных из этих двух
  файлов (сейчас там 6+ печатей: `load_model_data` 2, `read_csv`/`read_exec_time`/
  `read_dat` по 1, `write_comment` 1, `race_zip` 5).
- Новые тесты в `tests/` (headless) — 3 случая архива + фолбек-контракт `read_*`.

## Открытые вопросы

- Контракт на границе: `returns.Result` (как `@safe` `read_dat_no_header` и
  race_zip-паттерн) или конкретное исключение с сообщением? Что сейчас ловят
  вызывающие `RaceModel.load` в `gui/` (страница результатов) — если там уже
  есть try/except, guard в модели может быть дублирующим; проверить до выбора.
- Молчаливые фолбеки `read_csv`/`read_dat`: часть — «серия не отрисовалась»
  (пустой график норм для графиков), часть — реальная потеря данных. Где граница?
  Предложение: фолбек остаётся только в read-путях графиков, путь `load` —
  строгий (без фолбека).
- Валидация на входе: в `RaceModel` или раньше (workspace-слой: `Navigator` /
  `layers` / `WorkspaceAdapter` при перечислении `races/`)? Если слой уже
  фильтрует не-zip — guard в модели остаётся «второй линией», но не первой.
- `write_comment`: кто вызывает (GUI-диалог комментария?) и где показывать ошибку?
  Если вызов только из GUI — достаточно исключения с сообщением; если из headless —
  `Result`.

## Связь

- [`repo-quality-review.md`](repo-quality-review.md) — раздел 6 (побочные эффекты
  и молчаливые фолбеки), раздел 2 (`print`), приоритет 5;
- [`spectrum-export-to-text.md`](spectrum-export-to-text.md) — тот же файл/паттерн
  `race_zip.py:100-105`, не дублировать работу;
- [`agent-integration.md`](agent-integration.md) — агент открывает results в
  workspace (`races/*.zip`), битый архив — его сценарий тоже;
- [`done/headless-run-cli.md`](done/headless-run-cli.md) — архив собирается в
  `run_headless`, `get_exception_traceback` на этом пути.
