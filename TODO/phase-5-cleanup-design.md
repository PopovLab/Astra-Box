# Фаза 5: удаление легаси, packaging, `AGENTS.md`

Статус: `[ ]` — дизайн на согласовании. Родительская тема —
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

### Q2. Packaging

- **(A) Минимально:** в `pyproject.toml`
  `[tool.hatch.build.targets.wheel] packages = ["AstraBox", "core",
  "src/astra_box"]`; `uv sync`; убрать bootstrap `src` из `main.py` и
  `tools/smoke_test.py`. `AstraBox/`/`core/` остаются в корне.
- **(B) Переезд:** перенести `AstraBox/` и `core/` в `src/`
  (`packages = ["src/AstraBox", "src/core", "src/astra_box"]`), как в исходном
  плане; много git-rename, правится карта в `AGENTS.md`/`run.bat`.

Рекомендация: **(A)** сейчас, **(B)** — отдельной задачей.

## Порядок шагов (каждый — зелёный коммит)

1. `core/kernel.py` → `WorkspaceAdapter`; убрать `WorkSpace`.
2. Удалить `AstraBox/Kernel.py`, `AstraBox/WSL.py`,
   `AstraBox/Models/ModelFactory.py`, `AstraBox/WorkSpace.py`; мёртвый импорт в
   `FRTCPage`; удалить `tests/test_workspace.py`; почистить `smoke_test.py`.
3. RT v1 — по решению Q1.
4. Packaging — по решению Q2; снять bootstrap `src` в `sys.path`.
5. `AGENTS.md` (карта, таблица «активная/устаревшая», DoD) + статусы `TODO/`.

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
