# Headless-запуск расчёта ASTRA (CLI) — вариант B

Статус: `[x]` — выполнено (headless CLI работает, GUI проверен вручную).
Смежная тема —
[`core-kernel-refactor.md`](core-kernel-refactor.md) (выделение `AstraJob`).

## Контекст

Запуск расчёта сегодня возможен **только через GUI**: `Pages/RunAstraPage.py`
собирает `Task` → `Kernel.start(...)` → `core/kernel.py: _run_astra`. Из
командной строки / headless запуска нет.

Потребность пришла из workspace-репозитория **FRTC_v8** (см. там скилл
`frtc-compile-check`): ИИ-агенту нужно править Fortran-исходники `sbr/*.f90` и
**запускать** расчёт, чтобы получать результаты, а не только проверять
компиляцию. Агент работает из PowerShell/Windows, GUI поднять не может.

Сейчас агент может:
- читать/писать файлы workspace;
- проверять компиляцию `sbr/` через `ifort` в WSL (скилл в FRTC_v8).

Не может: выполнить полный расчёт (нужно собрать `race_data.zip`, разложить по
профилю ASTRA, запустить `astra`, забрать `dat`/`lhcd`).

## Что переиспользовать (не дублировать)

Поток `Kernel._run_astra` (`core/kernel.py`) уже делает всё нужное:

1. `Config.get_astra_profile(task.astra_profile)` → `home`/`profile`;
2. `RaceZip.create_race_zip(work_space, task)` → `race_data.zip`;
3. `WSLRunner`: `clear_work_folders` → `put_file` + `unzip -o` в
   `{astra_home}/{astra_user}`;
4. `./run_astra.sh {astra_user} {task.exp} {task.equ} {options}`;
5. `zip -r race_data.zip dat` + `lhcd` → `get_file` в
   `races/{task.name}.zip`;
6. дописать `task.json` + `kernel.log`.

Проверенные факты по окружению (эта машина):
- WSL `Ubuntu-20.04`; профили: `/home/tmp8/ASTRA-6` (`a4`), `/home/tmp8/ASTRA-7`
  (`a3`), `/home/tmp8/ASTRA` (`a1`) — как в `data/config.json`.
- Билд/запуск — `ifort` (платформа `Intel-oneAPI`, `.exe/astrarc`);
  `run_astra.sh` сам делает `source ~/intel/oneapi/setvars.sh`.
- `sbr/*.f90` компилируются скриптом `Astra/.exe/Checklbu` **в порядке имени**
  (`0_`, `1_`, `2_`, …) в user-библиотеку профиля.
- **`run_astra.sh` без shebang.** Под `timeout` (GNU `execvp` → ENOEXEC)
  скрипт попадает в `/bin/sh` (dash): `source: not found`, `ifort: Command not found`,
  ASTRA молча ничего не считает (rc всё равно 0). Поэтому везде запускаем
  явно: `bash ./run_astra.sh ...`.

## Предлагаемый интерфейс

Отдельный entry point, чтобы не поднимать Tk (`main.py` сейчас =
`App.App().mainloop()`):

```powershell
uv run python tools/run_task.py `
  --workspace D:\Code\FRTC_v8 `
  --name test_run `
  --exp <exp_name> --equ <equ_name> `
  --frtc <name>.frtc --spectrum <name>.spm `
  --profile "Astra-6 a4" `
  --options no_pause `
  --timeout 3600
```

- `--workspace` — корень workspace (`WorkspaceNavigator`/`WorkspaceAdapter`).
- `--name` — имя архива `races/<name>.zip` (по умолчанию — timestamp).
- `--exp/--equ/--frtc/--spectrum` — имена файлов в слоях (или `*.*` → `TaskList`,
  если решим поддержать мультизапуск; сейчас ветка закомментирована).
- `--profile` — ключ из `data/config.json`.
- `--options` — 4-й аргумент `run_astra.sh`. **Для headless обязателен
  `no_pause`**: с `pause` скрипт ждёт Enter и зависает.
- `--timeout` — прерывание по таймеру (замена ручного Abort в окне WSL,
  которого в headless нет). Реализуется на стороне Linux: в WSL есть GNU
  `timeout` (coreutils 8.30 в Ubuntu-20.04):
  `timeout -k 10 <secs> bash ./run_astra.sh ...`. `timeout` запускает команду
  в своей группе процессов и шлёт сигнал всей группе (SIGTERM, затем
  через `-k 10` SIGKILL) — `astra` умирает вместе с bash-скриптом.
  **Дефолт — из `data/config.json`: 10 минут (600 с)**; `--timeout` перекрывает
  его, `--timeout 0` — без таймаута. Grace-период `-k 10` — константа в коде.
  Архив собирается в любом случае (как при ручном обрыве). При таймауте exit
  code CLI — `124` (родной код GNU timeout).
- Лог — `loguru` в stdout + файл (как `kernel_{id}.log`), содержимое
  по-прежнему кладём в zip как `kernel.log`.

Альтернатива — подкоманда в `main.py` (`main.py run ...`), но тогда `argparse`
должен ветвиться **до** создания `tk.Tk`. Отдельный `tools/run_task.py` проще и
не трогает GUI-путь.

## Предлагаемые шаги (каждый — зелёный коммит)

1. **[x] Вынести оркестрацию из `Kernel._run_astra` в `AstraJob`**
   (`core/astra_job.py`, см. `core-kernel-refactor.md`, шаг 1). Behavior-preserving.
   (Коммит `205943b`.)
2. **[x] Headless-запуск в `core/wsl.py`:** `WSLRunner.run_headless(wsl_work_folder,
   command, timeout_s=None) -> int` — прямой `wsl --cd ...` без окна, стриминг
   stdout/stderr в лог (stdout — `INFO`, stderr — `ERROR`), явное ожидание и
   return code; с `timeout_s` — `wsl --cd ... timeout -k 10 <secs> ...`,
   rc=124 — таймаут. `_decode_line` — utf-8 с `errors='replace'` (не-ASCII
   вывод больше не валит стриминг). Тесты — `tests/test_wsl_runner.py`.
   (Коммит см. git log.)
3. **[x] Headless-режим и таймаут в `AstraJob` + конфиг:**
   `Config.get_run_timeout()` / `DEFAULT_RUN_TIMEOUT = 600` (блок
   `"Run": {"timeout": 600}` в локальном `data/config.json`, в git не идёт);
   `AstraJob(log, log_file, headless=False, timeout_s=None)` — при `headless=True`
   вызывается `runner.run_headless(..., timeout_s=...)`, `run()` возвращает
   статус (0 — ок, 124 — таймаут, 1 — инфраструктурный сбой, иное — rc
   `run_astra.sh`); при таймауте архив всё равно собирается + warning в лог.
   Тесты: `tests/test_config.py`, `tests/test_astra_job.py`.
4. **[x] `tools/run_task.py`** — разбор аргументов (`--workspace`, `--exp`/`--equ`/
   `--frtc`/`--spectrum`/`--profile`/`--name`/`--options`/`--timeout`; недостающее —
   из `races/last_task`), вызов `AstraJob(headless=True, timeout_s=...)`, лог в
   stdout + `logs/run_task_<name>.log`, печать пути к zip, exit code = статус.
   Живая проверка на FRTC_v8: `--timeout 5` → rc=124 + частичный архив;
   полный прогон → rc=0, архив с `dat`/`lhcd`/`task.json`/`kernel.log`.
   Найдено и исправлено: `bash ./run_astra.sh` (см. факт про shebang выше);
   `AstraBox/Models/Spectrum.py` больше не тянет `tkinter` (был неиспользуемый
   импорт `messagebox`) → `import tools.run_task` не грузит GUI.
   Тесты — `tests/test_run_task.py`.
5. **[x] `AGENTS.md` / `TODO`** — обновлены (`run_headless`, `bash ./run_astra.sh`,
   `tools/run_task.py`). GUI-прогон проверен вручную; тема перенесена в `done/`.

## DoD

- `uv run python tools/run_task.py --workspace <ws> ... --options no_pause`
  headless создаёт `races/<name>.zip` с `dat`, `lhcd`, `task.json`, `kernel.log`.
- `import tools.run_task` не тянет `tkinter`.
- `compileall -q AstraBox core src tools` → 0; `pytest tests` — зелёные.
- GUI-путь не сломан: старый запуск через **Run ASTRA** работает как раньше.
- В `run_astra.sh` не появляется ожидание ввода при `no_pause`.
- `--timeout N`: расчёт дольше N секунд прерывается (SIGTERM → SIGKILL),
  `races/<name>.zip` всё равно собирается с тем, что успело появиться в
  `dat`/`lhcd`, в логе — предупреждение о таймауте.

## Риски / ограничения

1. **WSL есть только на Windows-машине разработчика** — CI-тесты только через
   мок `WSLRunner`; реальный прогон проверяется вручную.
2. **`clear_work_folders` затирает живой профиль** ASTRA. Headless-CLI ведёт себя
   так же, как GUI (это нормально), но при параллельных запусках возможны гонки —
   сериализовать (один расчёт за раз).
3. **Отмена/таймаут** расчёта не поддержаны: `WSLRunner.start_exec` ждёт
   завершения. Для долгих прогонов может понадобиться таймаут (отдельная тема).
4. Ассемблирование `lhcd/parameters.nml`/`spectrum.dat` — на стороне `RaceZip`,
   CLI лишь переиспользует существующий код.

## Решения по вопросам (согласовано с человеком)

1. **Entry point** — отдельный `tools/run_task.py` (не подкоманда `main.py`).
2. **`--options`** — настраиваемый параметр CLI, дефолт `no_pause`.
3. **Мультизапуск** (`--exp '*.*'` через `TaskList`) — позже, не в этой задаче.
   Ветка в `Kernel._run_astra` остаётся как есть.
4. **Exit code / `tmp/err.tmp`** — **вариант A**: CLI возвращает ненулевой exit
   code только при инфраструктурных сбоях (нет профиля / `RaceZip` failure /
   ошибка WSL), при успешной сборке zip — 0; при таймауте — `124`. Код возврата
   ASTRA (B) и парсинг `tmp/err.tmp` (C) — вынесены за рамки этой задачи.
5. **Таймаут** — дефолт 10 мин из `data/config.json`, флаг `--timeout`
   перекрывает (`0` — без таймаута), `-k 10` — константа, exit code при
   таймауте — 124.
   Ключ в конфиге: новый верхнеуровневый блок (напр. `"Run": {"timeout": 600}`)
   + хелпер в `AstraBox/Config.py` (напр. `get_run_timeout() -> int` с fallback
   600, если ключа нет — старые `config.json` остаются совместимыми).
   `data/config.json` в git не хранится — ключ дописывается в локальный файл
   на машине (не коммитится).

## Открытый вопрос: exit code и диагностика (п.4)

Факты из кода:

- `script/run_astra.sh`: `$1/.exe/astra $2 $3`, затем `case $4 ... echo`.
  Код возврата `astra` **теряется** — последняя команда скрипта `echo`
  всегда даёт 0. Значит, даже с ожидающим запуском WSL код возврата
  `run_astra.sh` не несёт информации о статусе ASTRA.
- `WSLRunner.start_exec` = `start wsl --cd ...`: сама команда `start`
  возвращается сразу (0.02 с), но дочерний `wsl` **наследует пайпы** родителя —
  поэтому `progress_run` в `asyncio` фактически ждёт конца ASTRA (проверено:
  `sleep 1` → 1.1 с, `sleep 4` → 4.1 с). Т.е. GUI-путь ждёт завершения
  (на этом и основан workflow: Abort в окне → окно закрывается → пайпы
  закрываются → ядро упаковывает то, что есть). Механизм неявный и хрупкий —
  в headless-варианте (шаг 2) заменить на явное ожидание + return code.
- `tmp/err.tmp` в коде проекта нигде не упоминается — формат/наличие файла
  не проверены на живом профиле.

Варианты (выбран **A**):

- **A (минимальный, выбран):** CLI различает только
  инфраструктурные сбои (нет профиля, `RaceZip` failure, ошибка WSL) →
  ненулевой exit code; при успешной сборке zip — 0. Диагностика — `kernel.log`
  в архиве и stdout.
- **B (A + код возврата ASTRA):** дополнительно патч `run_astra.sh`
  (`rc=$?` сразу после `astra`; `exit $rc` в конце, `pause`-ветка
  сохраняется). GUI это не ломает (exit code там не читается).
  Нужен реальный прогон для проверки, что `astra` возвращает вменяемый rc
  (в т.ч. при ошибке компиляции `sbr/`).
- **C (B + парсинг `tmp/err.tmp`):** после прогона читать файл ошибок из
  профиля и печатать его в лог/CLI. Требует разведки: где именно профиль
  пишет ошибки компиляции/рантайма и стабилен ли формат. Скорее отдельная
  тема после первого живого прогона.

## Связь

- [`core-kernel-refactor.md`](../core-kernel-refactor.md) — выделение `AstraJob`
  (шаг 1 этой задачи опирается на него).
- [`astra-no-display.md`](../astra-no-display.md) — режим ASTRA без X-дисплея
  (сейчас `DISPLAY` в headless наследуется — X-окно появляется и умирает
  штатно; выведено в отдельную задачу).
- `AGENTS.md` — «Поток запуска расчёта», «Активная vs устаревшая реализация».
- FRTC_v8 — скилл `frtc-compile-check` (проверка компиляции `sbr/` без запуска).
