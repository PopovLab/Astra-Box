# Фаза 5: удаление легаси, packaging, `AGENTS.md`

Статус: `[x]` — фаза 5 завершена (шаги 1–5; Q1=A, Q2=A). Родительская тема —
[`src-astra-box-navigator.md`](src-astra-box-navigator.md).
Опирается на завершённую фазу 4 —
[`consumer-migration-phase-4-design.md`](consumer-migration-phase-4-design.md).

## Цель

Убрать мёртвый/устаревший код, снять временный bootstrap `src` в `sys.path`,
настроить packaging так, чтобы `astra_box` ставился editable (тогда `import
astra_box` работает без хаков), и обновить `AGENTS.md`. Потребители уже
полностью на `WorkspaceAdapter`/`WorkspaceNavigator` (фаза 4).

## Инвентарь легаси (проверено grep)

### Точно удаляем (мёртвое)

- `AstraBox/Kernel.py` — legacy asyncio-ядро; никем не импортируется, зовёт
  несуществующий `ModelFactory.prepare_task_zip`.
- `AstraBox/WSL.py` — legacy WSL; импортится только `AstraBox/Kernel.py`.
- `AstraBox/Models/ModelFactory.py` — после фазы 4 живых вызовов нет
  (импортировался только `Kernel.py`).
- `AstraBox/WorkSpace.py` — после правки `core/kernel.py` и удаления
  `ModelFactory` потребителей не остаётся.

### Требует правки перед удалением `WorkSpace`

- **`core/kernel.py`** (АКТИВНЫЙ): `from AstraBox.WorkSpace import WorkSpace`;
  pattern `case {"work_space": WorkSpace() as w, ...}`; тип-хинт
  `_run_astra(work_space: WorkSpace, ...)`; `work_space.get_path('RaceModel')`.
  → заменить на `WorkspaceAdapter` (метод `get_path` у адаптера есть).
- `tools/smoke_test.py`: секция `[2/6] workspace (legacy)` и `[6/6]
  ModelFactory` — убрать, перенумеровать; `pythonpath`-bootstrap — см. Q2.
- `tests/test_workspace.py` — тесты поведения старого `WorkSpace`; удалить
  (поведение покрыто `tests/test_workspace_compat.py`).
- `AstraBox/Pages/FRTCPage.py:10` — мёртвый `import AstraBox.App as App` — убрать
  (в файле `App.*` не вызывается).

### `AstraBox/App.py` — НЕ удаляем

`main.py` держит `App.App()` (Tk-корень, стили, `create_window`). Перенос в
`src/astra_box/app.py` в этой фазе не делаем.

## Открытые вопросы (нужно «да»)

### Q1. Судьба RT v1 (`_v1`-стек)

Затронутые модули: `Models/SpectrumModel_v1.py`, `Views/SpectrumView_v1.py` и
проводка — `Pages/RayTracingPage.py`, `Models/RTModel.py` (методы, возвращающие
`SpectrumModel_v1`), `Models/RaceModel.py:185`, `Views/SpectrumView.py`
(v1-summary), `RaceTab/TrajectoryTabView.py` (`TrajectoryView_v1`),
`Pages/SpectrumPage.py` (v1-ветки).

- **(A)** Удалить весь v1-стек и вывести из эксплуатации RT целиком
  (`RTModel`, `RayTracingPage`, поле `task.rt`, слой `ray_tracing`,
  `RunAstraPage`/`Window`-ветки RT). «Раз не поддерживаем — убираем». Крупно:
  затрагивает `Task`, `Astra`, навигатор/слои, тесты.
- **(B)** Удалить только два `_v1`-модуля, а `RTModel`/`RayTracingPage`/`.rt`
  оставить без спектрального превью. Полумера: страница RT теряет содержимое.
- **(C)** Оставить v1 **замороженным** (как сейчас: заглушка
  `NotImplementedError`), ничего не удалять.

Рекомендация: **(A)**, если ray tracing (`RTModel`) в проекте больше не нужен;
иначе **(C)**.

**Решение (принято): (A)** — RT-стек удалён полностью. Старые архивы
результатов (v1) больше не открываются: `RaceModel.load_model_data` бросает
понятную ошибку. `TrajectoryView_v1`/`ToolBox/TrajectoryPlot.py` **не** тронуты
(это формат файлов траекторий ASTRA, а не RT).

### Q2. Packaging

- **(A) Минимально:** в `pyproject.toml`
  `[tool.hatch.build.targets.wheel] packages = ["AstraBox", "core",
  "src/astra_box"]`; `uv sync`; убрать bootstrap `src` из `main.py` и
  `tools/smoke_test.py`. `AstraBox/`/`core/` остаются в корне.
- **(B) Переезд:** перенести `AstraBox/` и `core/` в `src/`
  (`packages = ["src/AstraBox", "src/core", "src/astra_box"]`), как в исходном
  плане; много git-rename, правится карта в `AGENTS.md`/`run.bat`.

Рекомендация: **(A)** сейчас, **(B)** — отдельной задачей.

**Решение (принято): (A)** — в `pyproject.toml` добавлен
`[tool.hatch.build.targets.wheel] packages = ["AstraBox", "core",
"src/astra_box"]`; `uv sync` пересобрал editable-установку (`.pth` добавил
`src`); bootstrap `src` убран из `main.py`/`tools/smoke_test.py`, лишний
`pythonpath = ["src"]` из `pyproject.toml` удалён.

## Порядок шагов (каждый — зелёный коммит)

1. ✅ `core/kernel.py` → `WorkspaceAdapter`; убрать `WorkSpace` (коммит
   `fix(kernel): use WorkspaceAdapter in Kernel dispatch…`).
2. ✅ Удалить `AstraBox/Kernel.py`, `AstraBox/WSL.py`,
   `AstraBox/Models/ModelFactory.py`, `AstraBox/WorkSpace.py`; мёртвый импорт в
   `FRTCPage`; удалить `tests/test_workspace.py`; почистить `smoke_test.py`
   (коммит `refactor(legacy): remove dead Kernel/WSL/ModelFactory/WorkSpace…`).
3. ✅ RT v1 удалён по решению Q1=A (коммит `refactor(rt): remove legacy ray tracing stack`).
4. ✅ Packaging по Q2=A; bootstrap `src` в `sys.path` снят.
5. ✅ `AGENTS.md` (карта, таблица «активная/устаревшая», DoD) + статусы `TODO/`.

## Шаг 2 — детальный план (удаление легаси)

Цель: убрать последние живые ссылки на старый workspace-слой и мёртвые дубли
ядра. Все правки — в **одном** коммите (модули импортируют друг друга).

### Карта ссылок (проверено grep)

Живые ссылки на удаляемое:

- `AstraBox/Kernel.py` → `from AstraBox.Models import ModelFactory` (стр. 17),
  `import AstraBox.WorkSpace as WorkSpace` (19), `import AstraBox.WSL as WSL` (22);
  вызов несуществующего `ModelFactory.prepare_task_zip` (169).
- `AstraBox/Models/ModelFactory.py` → `import AstraBox.WorkSpace as WorkSpace`
  (17) и обращения к `WorkSpace.folder/...` — старый API, которого уже нет.
- `tools/smoke_test.py` → `from AstraBox.WorkSpace import WorkSpace` (49),
  `from AstraBox.Models import ModelFactory` (77).
- `tests/test_workspace.py` → `from AstraBox.WorkSpace import FolderItem, WorkSpace` (22).

Комментарии-реликты (убрать — нужно для DoD-grep «пусто»):
`AstraBox/Models/FRTCModel.py:9` (`#import AstraBox.WorkSpace`),
`AstraBox/Pages/RunAstraPage.py:14` (`#import AstraBox.Kernel`),
`AstraBox/Pages/TextPage.py:39` (`#if ModelFactory…`),
`AstraBox/RaceZip.py:133` (закомментированный `ModelFactory.load`),
`AstraBox/Dialogs/Setting.py:31,40` (`#loc = WorkSpace…`).

Доказательство «мёртвости»: `AstraBox/Kernel.py`/`AstraBox/WSL.py` не
импортируются нигде, кроме друг друга; `ModelFactory` не используется живым
кодом (только `Kernel.py` + smoke); после шага 1 `core/kernel.py` больше не
импортирует `WorkSpace`.

### Правки (по файлам)

1. **`tools/smoke_test.py`**
   - удалить `workspace_check()` (импорт `WorkSpace`) и секцию
     `[2/6] workspace (legacy)`;
   - `model_factory_check()` → заменить на проверку через новый API:
     `nav = WorkspaceNavigator(tmp).ensure(); nav.create('SpectrumModel', 'gauss')`
     (класс `ModelFactory` удаляется);
   - перенумеровать секции `[N/6]` → `[N/4]`;
   - блок `pythonpath`-bootstrap `src` **не трогать** (снятие — шаг 4).
2. **`tests/test_workspace.py`** — удалить файл (поведение покрыто
   `tests/test_workspace_compat.py`).
3. **`AstraBox/Pages/FRTCPage.py`** — убрать мёртвый `import AstraBox.App as App`
   (стр. 10; `App.*` в файле не вызывается).
4. Убрать комментарии-реликты из списка выше.
5. **Удалить файлы**: `AstraBox/Kernel.py`, `AstraBox/WSL.py`,
   `AstraBox/Models/ModelFactory.py`, `AstraBox/WorkSpace.py`.

### Требования к порядку

- Всё — в **одном** коммите: `smoke_test.py` импортирует
  `WorkSpace`/`ModelFactory`, а `import_package_tree("AstraBox")` обходит
  `Kernel.py`/`WSL.py`/`ModelFactory.py`. Удаление по частям → красный smoke.
- Перед удалением убедиться, что шаг 1 применён: иначе `core/kernel.py` дёрнет
  удалённый `WorkSpace`.

### Проверка шага 2

- `compileall -q AstraBox core src main.py` → 0;
- `python tools\smoke_test.py` → `ALL OK`;
- `pytest tests` → зелёные;
- `grep -rn "AstraBox\.WorkSpace\|AstraBox\.Kernel\|AstraBox\.WSL\|\bModelFactory\b" AstraBox core tools tests` — пусто;
- **вручную** (дисплей + WSL/ASTRA): запуск расчёта из GUI — сценарий, который
  затронет удаление `WorkSpace`, проверить отдельно.

## DoD фазы 5

- `compileall -q AstraBox core src main.py` → 0;
- `pytest tests` — зелёные;
- `tools/smoke_test.py` → `ALL OK`;
- `grep -rn "AstraBox\.WorkSpace\|AstraBox\.Kernel\|AstraBox\.WSL\|\bModelFactory\b"
  AstraBox core` — пусто;
- `import astra_box` без bootstrap (`sys.path`-хака);
- **вручную**: `uv run python main.py` открывает GUI; открыть workspace.

## Риски

1. Удаление `WorkSpace` без правки `core/kernel.py` ломает **активный** запуск
   расчёта (шаг 1 обязателен и идёт первым).
2. `uv sync` перегенерирует editable-инсталляцию — убедиться, что `.pth`
   подхватывает `src/astra_box`; иначе `main.py`/`smoke_test.py` не найдут пакет
   после снятия bootstrap.
3. RT v1 (Q1) — единственная необратимая потеря функциональности; удалять
   только по явному «да».
4. GUI-проверка — только вручную (headless не покрывает).
