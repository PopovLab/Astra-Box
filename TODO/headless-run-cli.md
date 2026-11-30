# Headless-запуск расчёта ASTRA (CLI) — вариант B

Статус: `[ ]` — предложение. Смежная тема —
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
  --options no_pause
```

- `--workspace` — корень workspace (`WorkspaceNavigator`/`WorkspaceAdapter`).
- `--name` — имя архива `races/<name>.zip` (по умолчанию — timestamp).
- `--exp/--equ/--frtc/--spectrum` — имена файлов в слоях (или `*.*` → `TaskList`,
  если решим поддержать мультизапуск; сейчас ветка закомментирована).
- `--profile` — ключ из `data/config.json`.
- `--options` — 4-й аргумент `run_astra.sh`. **Для headless обязателен
  `no_pause`**: с `pause` скрипт ждёт Enter и зависает.
- Лог — `loguru` в stdout + файл (как `kernel_{id}.log`), содержимое
  по-прежнему кладём в zip как `kernel.log`.

Альтернатива — подкоманда в `main.py` (`main.py run ...`), но тогда `argparse`
должен ветвиться **до** создания `tk.Tk`. Отдельный `tools/run_task.py` проще и
не трогает GUI-путь.

## Предлагаемые шаги (каждый — зелёный коммит)

1. Вынести оркестрацию из `Kernel._run_astra` в функцию/класс без Tk
   (см. `core-kernel-refactor.md`, шаг 1: `AstraJob`). Behavior-preserving.
2. Вынести в `_run_astra` отдельную «headless» реализацию шага 4: сейчас
   `WSLRunner.start_exec` использует Windows `start wsl ...` (новое окно) —
   для CLI нужен вариант с захватом stdout/stderr (`wsl --cd ... bash -lc`,
   стриминг как в `progress_run`).
3. Добавить `tools/run_task.py`: разбор аргументов, загрузка `Task`
   (`Task`/`WorkspaceAdapter`), вызов `AstraJob`, печать итогового пути к zip.
4. Тесты без WSL: мок `WSLRunner` → проверяем, что собирается `race_data.zip`
   и вызывается нужная команда с `no_pause`.
5. Обновить `AGENTS.md` (карта кода + раздел «Поток запуска») и `TODO/README.md`.

## DoD

- `uv run python tools/run_task.py --workspace <ws> ... --options no_pause`
  headless создаёт `races/<name>.zip` с `dat`, `lhcd`, `task.json`, `kernel.log`.
- `import tools.run_task` не тянет `tkinter`.
- `compileall -q AstraBox core src tools` → 0; `pytest tests` — зелёные.
- GUI-путь не сломан: старый запуск через **Run ASTRA** работает как раньше.
- В `run_astra.sh` не появляется ожидание ввода при `no_pause`.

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

## Открытые вопросы

1. Где entry point: `tools/run_task.py` или подкоманда `main.py`?
2. Нужен ли `--options` (по умолчанию `no_pause`) или жёстко `no_pause`?
3. Поддержать `--exp '*.*'` (мультизапуск через `TaskList`) сейчас или позже?
4. Возвращать exit code по статусу ASTRA (0/1) и парсить `tmp/err.tmp` из
   профиля для диагностики ошибок компиляции — делать в этой задаче?

## Связь

- [`core-kernel-refactor.md`](core-kernel-refactor.md) — выделение `AstraJob`
  (шаг 1 этой задачи опирается на него).
- `AGENTS.md` — «Поток запуска расчёта», «Активная vs устаревшая реализация».
- FRTC_v8 — скилл `frtc-compile-check` (проверка компиляции `sbr/` без запуска).
