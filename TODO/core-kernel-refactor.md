# Рефакторинг ядра запуска (`engine/`): разделить lifecycle и оркестрацию (вариант C)

Статус: `[~]` — шаги 0 (P1), 1 и 2 сделаны. Родительская тема —
[`src-astra-box-navigator.md`](done/src-astra-box-navigator.md). В фазу 5 **не входит** —
выполнять отдельной задачей **после** неё.

## Контекст

`astra_box/engine/kernel.py` — **активный** запуск ASTRA (см. `AGENTS.md`, раздел
«Активная vs устаревшая реализация»). Сейчас один класс `Kernel` совмещает
три роли:

1. **lifecycle потока** — `_thread`, `_stop_flag`, `is_running`, `start()`/`stop()`;
2. **маршрутизация логов** — на каждый инстанс вешает 2 обработчика loguru
   (файл + очередь) и отдаёт их GUI через `message_queue`;
3. **оркестрация расчёта** — `_run_astra`: профиль ASTRA → `RaceZip` →
   WSL put/unzip/exec → упаковка `dat`/`lhcd` → `get_file` → append
   `task_list.json` + `kernel.log`.

Плюс демо-ветка `_run_test` и диспетчер на `match kwargs`.

`AstraBox/Kernel.py` (asyncio-дубль) к этой теме отношения не имеет — он
удаляется в фазе 5. Здесь речь только про `engine/kernel.py` и `engine/runners/wsl.py`.

Смежная тема «мёртвых дублей»: [`legacy-duplicate-modules.md`](legacy-duplicate-modules.md).

## Проблемы (проверено)

| # | Проблема | Следствие |
|---|---|---|
| **P1** | Обработчики loguru глобальны и **никогда не снимаются**. `Kernel.__init__` → `self.log.add(...)`, `RunAstraPage.run_task` создаёт новый `Kernel()` на каждый запуск. Файловый sink — **без фильтра**. | Растёт число обработчиков (утечка); `kernel_1.log` получает сообщения kernel 2, 3, … Этот файл кладётся в zip как `kernel.log` → **загрязняется результат расчёта**. Доказано экспериментом: `l1.info("..."); l2 = make(2); l2.info("...")` → в `k1.log` обе строки. |
| **P2** | `stop()` не прерывает ASTRA: `_stop_flag` выставляется, но `_run_astra` его не проверяет. Прерывается только `_run_test`. В GUI `terminate()` уже честно пишет «Прерывание не работает». | Нельзя отменить реальный расчёт. |
| **P3** | `process_msg_queues` перезапускает себя через `self.after(100, ...)`, и `run_task` зовёт его заново на каждый запуск. | После N запусков крутятся N таймеров на одной очереди `self.kernel`. |
| **P4** | God-method `_run_astra` смешивает `Config`, WSL, `RaceZip`, `zipfile`, логирование и `print`. | Не тестируется headless, тяжело читать/менять. |
| **P5** | `match kwargs` как диспетчер; `_run_test` в проде; `print()` вперемешку с `self.log`; `except Exception as e` — `e` не используется. | Хрупкость и шум. |
| **P6** | `is_running` меняется из разных потоков без блокировки. | Гонки при быстрых старт/стоп. |

## Целевая архитектура

Разделить на два класса по зонам ответственности:

```text
src/astra_box/engine/
├── job.py              # Job: поток + stop_flag + очередь + управление обработчиками логов
├── kernel.py           # Kernel(Job) — GUI-обёртка
├── astra_job.py        # AstraJob: профиль → RaceZip → WSL → packaging (чистая оркестрация)
└── runners/wsl.py      # WSLRunner (роль не меняется)
```

**`Job`** — переиспользуемый исполнитель:

- владеет потоком, `stop_flag`/`is_cancelled()`, `message_queue`, `__DONE__`;
- принимает callable-job и запускает его в потоке;
- **сам** управляет обработчиками loguru: хранит `handler_id`, снимает их в
  `finally` (`logger.remove(id)`), файловый sink — с фильтром по `job_id`
  (защита от перекрёстного загрязнения, P1);
- не знает про ASTRA/Config/WSL.

**`AstraJob`** — оркестрация расчёта:

- вынесена из `_run_astra` без смены поведения;
- между этапами проверяет `is_cancelled()` (P2);
- `print` → переданный логгер, убрать мёртвый `e`.

GUI-контракт (`message_queue`, `__DONE__`, `is_running`, `kernel_id`) временно
сохраняем: `RunAstraPage` не переписываем в этой задаче.

Прочее:

- `_run_test` вынести в `tests/` (P5);
- убрать `match kwargs`, запускать явную job-функцию (P5);
- дедуплицировать опрос очереди на стороне GUI — **отдельный** пункт, можно не
  здесь (P3).

## Предлагаемые шаги (каждый — зелёный коммит)

0. **[x] P1: снимать обработчики loguru в `finally` + фильтр файлового sink
   по `kernel_id`.** Сделано: обработчики создаются в `Kernel.start()`
   (`_setup_handlers`, id → `_handler_ids`), оба sink'а (файл + очередь)
   фильтруются по `kernel_id` (`_own`), снимаются в `_run` `finally` через
   `Kernel.close()` (идемпотентно). Тесты — `tests/test_kernel.py`.
1. **[x] Вынести `AstraJob` из `_run_astra`** (behavior-preserving), вызвать из старого
   `Kernel`. Тесты через мок `wsl.create_runner`.
   Сделано: `astra_box/engine/astra_job.py` (`AstraJob(log, log_file)`, `run(ws, task, options)`, `print` → лог),
   `Kernel._run_astra` делегирует, тесты — `tests/test_astra_job.py` (моки WSL/Config/RaceZip).
2. **[x] Ввести `Job` (lifecycle + логи); `Kernel` становится тонкой обёрткой.**
   Сделано: `astra_box/engine/job.py` (`Job.start(target, *args, **kwargs)`, `result`,
   `is_cancelled()`, `stop()`, `close()`, обработчики loguru с фильтром по
   `job_id` — из шага 0); `astra_box/engine/kernel.py: Kernel(Job)` — свойство `kernel_id`
   → `job_id`, `start(work_space, task, options)` создаёт `AstraJob(self.log,
   self.log_file)` и вызывает `Job.start(job.run, ...)`; убраны `match kwargs`
   и `_run_astra`; `_run_test` пока остался (перенос в тесты — шаг 4).
   Тесты: `tests/test_job.py` (12), `tests/test_kernel.py` (4) — GUI-контракт и делегирование.
3. P2: проверка отмены между этапами AstraJob; включить `terminate()` в GUI.
4. P5: убрать `_run_test` в тесты, `match kwargs`, `print`; P6 — блокировка.
5. P3: единый опрос очереди на стороне `RunAstraPage`.

## DoD

- `compileall -q AstraBox core src main.py` → 0;
- `pytest tests` — зелёные (`tools/smoke_test.py` → `ALL OK`);
- headless-тест: два последовательных job → число обработчиков loguru не растёт,
  логи не пересекаются;
- нет `match kwargs` и `print(` в `engine/kernel.py`;
- `grep -rn "AstraBox\.WorkSpace\|AstraBox.Kernel" core` — пусто;
- **вручную**: `uv run python main.py` → запуск расчёта, отмена, повторный запуск.

## Риски

1. **GUI-проверка только вручную**: `RunAstraPage`/`message_queue` headless не
   покрываются. Контракт менять минимально.
2. **WSL нет в CI** — `AstraJob` тестируется только через мок `WSLRunner`.
3. Отмена расчёта (P2) упирается в `asyncio.run(progress_run(...))` в
   `engine/runners/wsl.py`: прерывание subprocess — отдельная подзадача, может выйти за
   рамки.
4. Порядок шагов: P1 трогает тот же файл, что и фаза 5 (шаг 1/2) — если делать
   P1 отдельно, не смешивать с удалением легаси.

## Открытые вопросы

1. Оставляем имя `Kernel` (совместимость с `RunAstraPage`) или переименовываем
   в `Job`/`KernelJob`? (влияет на правки потребителей)
2. `message_queue`+`__DONE__` оставляем или переходим на колбэк
   `on_message`/`on_done` (меньше связи с Tk `after`)?
3. Нужен ли мультизапуск (`task.exp == '*.*'`, сейчас ветка закомментирована) —
   см. [`legacy-duplicate-modules.md`](legacy-duplicate-modules.md)?
4. Прерывание subprocess (P2): терпим «не настоящую» отмену или переводим
   `engine/runners/wsl.py` на отменяемый `subprocess`/`asyncio` с таймаутом?

## Связь

- [`src-astra-box-navigator.md`](done/src-astra-box-navigator.md) — фазы 0–5, фон.
- [`phase-5-cleanup-design.md`](done/phase-5-cleanup-design.md) — удаление
  `AstraBox/Kernel.py`/`WSL.py` (фаза 5).
- [`legacy-duplicate-modules.md`](legacy-duplicate-modules.md) — «мёртвые дубли».
- `AGENTS.md` — «Активная vs устаревшая реализация», карта кода.
