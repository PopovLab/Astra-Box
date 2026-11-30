# Рефакторинг: пакет `src/astra_box` и замена `WorkSpace` на `Navigator`

Статус: `[x]` — фазы 0–5 выполнены (packaging — вариант A).

## Контекст

Планируется постепенный рефакторинг с переносом кода в `src/` и
переписыванием базовых классов. Согласованы:

- **имя нового пакета** — `astra_box` (в `src/`); старый `AstraBox/` остаётся
  на месте до подтверждения нового пути (разные имена — чтобы не было коллизии
  импортов двух пакетов `AstraBox`);
- **новый слой workspace** — по образцу `Navigator` из соседнего проекта
  `D:\Code\Wave2D\wave2d-visualizer\src\common` (`navigator.py`, `paths.py`,
  `settings.py`, `fsprobe.py`, `shell.py`, `wsl.py`);
- **порядок работ** — по фазам 0–5 (ниже), каждая фаза — отдельный коммит на
  ветке `dev`;
- **корни** — один workspace с подпапками (НЕ отдельный корень на слой);
- **настройки** — остаются наши `History.py`/`Config.py` (Wave2D `settings.py`
  не тащим).

## Мотивация: чем плох текущий `WorkSpace`

`AstraBox/WorkSpace.py` — god-object и смешение слоёв:

- `WorkSpace.__init__` делает всё: путь, обход папок, `messagebox` в
  конструкторе, IO моделей, spectrum-данные, last_task, help/readme.
- `Folder.remove()` дёргает `tk.messagebox.askquestion` — модель знает про UI.
- `Folder.exists()` пишет в `self._location` как побочный эффект; `_location`
  создаётся лениво — отсюда `spectrum-v1-location-path.md`.
- `WorkSpace.save_model` ветвится по `match type(model).__name__` — сравнение
  имён классов строкой, хрупко.
- `print()` вместо логирования; смесь исключений и `returns`.

## Разница философий `WorkSpace` vs `Navigator`

| | `WorkSpace` (сейчас) | `Navigator` (цель) |
|---|---|---|
| Состояние | stateful: `Folder`/`FolderItem`, `_content`, кэш | stateless: только `root: Path` + методы-дискаверы |
| Каталог | хардкод `default_catalog` | дискавер по ФС (`scandir`) |
| События | observer: `attach/detach/raise_event` | нет, GUI сам зовёт `populate()` |
| IO моделей | внутри (`save_model`/`load_model`) | нет — только пути |
| UI-знание | `messagebox` прямо в `Folder.remove` | полностью UI-агностичен |
| Настройки | `History` + `Config` | `settings.py` (per-navigator root + history) |

Вывод: `Navigator` — это не «подмена класса», а перестройка слоя workspace и
его потребителей. Всё «лишнее» (IO, события, диалоги) из навигатора выносится.

## Целевая структура

```text
src/astra_box/
├── common/            # портируется из wave2d
│   ├── fsprobe.py     # as-is: таймаут-проверки ФС (сетевые шары/WSL)
│   ├── shell.py       # as-is: open_folder / open_in_default_app
│   └── wsl.py         # as-is: обнаружение дистрибутивов → UNC-корни
├── navigator.py       # Navigator(base) + LayerNavigator + WorkspaceNavigator(фасад)
├── storage.py         # IO моделей: save/load/spectrum (заменяет IO в WorkSpace)
└── app.py             # новый App (шов входа)
```

`settings.py` из Wave2D не переносим — остаются наши `History.py`/`Config.py`
(решение 4).

Маппинг домена AstraBox на `Navigator`:

- `WorkspaceNavigator(root=workspace)` — фасад, как `DataNavigator`. Слои:
  `.exp`, `.equ`, `.sbr`, `.rt`, `.frtc`, `.spectrum`, `.races`
  (+ `.tmp`, `.spectrum_data`, `.doc`).
- exp/equ/sbr/rt/frtc/spectrum — обобщённый `LayerNavigator(SUBDIR, EXT)`;
  `races` — свой подкласс (`last_task`, `task.json`).
- `Navigator` **не знает** про `ExpModel`/`FRTCModel` — только пути.
  IO уходит в `storage.py`.

Маппинг API:

| Сейчас | Станет |
|---|---|
| `WorkSpace(loc)`, `.location` | `WorkspaceNavigator(root)`, `.root` |
| `.folder()`, `.folders`, `.folder_content()` | `.exp`, `.equ`, … + `layer.items()` |
| `.get_path(type, sub)` | `layer.path(sub)` (без аргументов — папка слоя) |
| `.save_model` / `.load_model` | `storage.save(model)` / `storage.load(path)` |
| `.refresh_folder` | удаляется → GUI зовёт `populate()` |
| `.get_last_task/save_last_task` | `races`-навигатор или `storage` |
| `.get_help_path/get_ReadMe` | `WorkspaceNavigator.help_path()/readme()` |
| `.load_spectrum_data` | `storage.load_spectrum(...)` |
| `Folder.attach/raise_event` | удаляется → `populate()` |
| `FolderItem` | обычный `Path` (вью строит GUI) |

## Фазы (согласованы)

0. Завести `pytest` + тесты на текущий `WorkSpace` (зафиксировать поведение).
1. Портировать `common/` (`fsprobe`, `shell`, `wsl` — как есть; `settings` —
   решить) в `src/astra_box/`. Нулевой риск, ничего не подключено.
2. Реализовать `navigator.py` (`Navigator`/`LayerNavigator`/`WorkspaceNavigator`) —
   чистый, полностью тестируемый headless код, рядом со старым.
3. `storage.py` (IO моделей) + **адаптер** совместимости со старым
   `WorkSpace` поверх `WorkspaceNavigator` — дизайн в
   [`storage-adapter-phase-3-design.md`](../storage-adapter-phase-3-design.md).
4. Переключать потребителей по одному: `App` → `Window` → `Pages` → `Views`
   (здесь умирает observer).
5. Удалить старые `WorkSpace`/`App`, оформить packaging и запись в `AGENTS.md`.

Фазы 1–3 безопасны и проверяются `compileall` + `smoke_test` + `pytest`.
Фазы 4–5 — только на живом GUI (нужен дисплей), высокий риск.

## Задачи

- [x] Фаза 0: `pytest` + тесты поведения `WorkSpace` (`tests/test_workspace.py`,
      22 теста). Добавлена dev-зависимость `pytest`, шаг pytest в DoD `AGENTS.md`.
- [x] Фаза 1: порт `common/` (`fsprobe`, `shell`, `wsl`) в `src/astra_box/`
      (+ `tests/test_common.py`, `pythonpath = ["src"]` в `pyproject.toml`).
      `settings.py` не переносим (см. вопрос 4).
- [x] Фаза 2: `navigator.py` + headless-тесты — `src/astra_box/navigator.py`,
      `tests/test_navigator.py` (16 тестов). Дизайн —
      [`navigator-phase-2-design.md`](navigator-phase-2-design.md).
- [x] Фаза 3 (вариант B): слои владеют моделями —
      `src/astra_box/workspace_layers.py` (`ModelLayer` + слои + фасад
      `WorkspaceNavigator`), `src/astra_box/workspace_compat.py` (адаптер
      старого `WorkSpace`), `tests/test_workspace_layers.py` (16) +
      `tests/test_workspace_compat.py` (13). `storage.py` НЕ создаём (решение
      юзера). Дизайн — [`model-layers-phase-3-design.md`](model-layers-phase-3-design.md).
- [x] Фаза 4: миграция потребителей (`App` → `Window` → `Pages` → `Views` →
      `Models/ModelFactory` → `RaceZip`). Дизайн —
      [`consumer-migration-phase-4-design.md`](consumer-migration-phase-4-design.md).
      Реальный код больше не использует `AstraBox/WorkSpace.py`; `_v1`
      заморожен (заглушка `NotImplementedError`).
- [x] Фаза 5: удаление старых `WorkSpace`, packaging (вариант A),
      `AGENTS.md`. `AstraBox/App.py` оставлен в корне (перенос в
      `src/astra_box/app.py` в этой фазе не делали).

## Замечание про editable-установку

Уточнение к анализу: проект **уже** ставится editable. `uv sync`/`uv add`
собирают wheel и кладут `.pth` (`_editable_impl_astrabox.pth`), добавляющий
корень репозитория в `sys.path`; дистрибутив называется `astrabox`, а
импортируется по-прежнему `AstraBox`. Это важно для фазы 5: при переезде в
`src/` hatchling должен указывать пакеты `src/AstraBox` и `src/core`
(`[tool.hatch.build.targets.wheel] packages = [...]`), а `.pth` будет
указывать на `src/`.

## Риски / болячки

1. **Уведомление UI об изменении workspace.** `ListView`/`TableView` сидят на
   `Folder.attach` + `raise_event(...)`. `Navigator` событий не знает. Вью
   придётся переписать на перестройку `populate()` (как `W2DNavigatorApp.populate`),
   но это **не отменяет** уведомление — вопрос лишь в том, где оно живёт
   (см. «Открытые вопросы», п. 2). Основной объём UI-работы, headless не
   проверяется. Карта использования observer'а — в разделе ниже.
2. **`FolderItem` как контракт.** `Pages` дергают
   `folder_item.path/.remove()/.on_update/.model_kind/.comment/.save_model()`.
   Навигатор вернёт `Path` — либо тонкая вью-модель, либо правки всех `Pages`.
3. **`comment` из zip** (в `races`) в `Path` не влезает — нужна обёртка.
4. **Совместимость со старым UI.** Чтобы старый `Window` заработал поверх
   `WorkspaceNavigator`, нужен адаптер (duck-typed под старый `WorkSpace`) — это и
   позволяет мигрировать по одному потребителю.
5. **`messagebox` в модели** уходит в UI — перенос кода заметен, но правилен.

## Observer: где используется (карта)

Площадь observer'а небольшая, но это **два разных механизма** «обнови UI»,
сейчас между собой не связанных.

### A. Классический observer (`Folder._observers`)

- определение — `AstraBox/WorkSpace.py`: `Folder._observers`/`attach`/`detach`/
  `raise_event` (стр. 77–90), `Folder.refresh()` → `raise_event('itemsRefresh')`
  (113–116), `Folder.remove()` → `raise_event('itemsRemoved')` (119–126);
- подписчики — всего 2, оба GUI-вьюхи: `Views/ListView.py:12`,
  `Views/TableView.py:12`; `folder_handler(event)` зовёт `update_tree()` и
  **игнорирует имя события** — сигнал не несёт данных, это чистый «перерисуй»;
- источники событий — `WorkSpace.refresh_folder(type)`: `Models/ModelFactory.py`
  (118, 123, 128, 133, 138), `Pages/ExpPage.py:44`, `FRTCPage.py:41`,
  `RayTracingPage.py:132,143`, `RunAstraPage.py:204`, `TextPage.py:37`,
  `Views/TextView.py:91`, `Window.py:120,126`; плюс `FolderItem.save_model` →
  `parent.refresh()` (`WorkSpace.py:53`);
- создаёт вьюхи с подпиской `Views/RackFrame.py` (top → ListView, bottom →
  TableView); `TaskListView` observer не использует.

### B. Колбэк `FolderItem.on_update`

Второй механизм — прибит к элементу, а не к папке: поле
`FolderItem.on_update` (`WorkSpace.py:37`), ставится в `TableView.update_tree`
(`TableView.py:89-90`, только для `races`), вызывается в
`Pages/RacePage.py:167-168` после сохранения комментария.

### Вывод

Событие не несёт данных ⇒ переход на `populate()` семантику не теряет.
Настоящая площадь observer'а — определение в `WorkSpace.py` + `ListView` +
`TableView` + `RackFrame`; всё остальное — только вызовы `refresh_folder`.

## Открытые вопросы

1. Фазы 0–5 — согласованы (да). Остальное ниже — на согласовании.
2. **Куда кладём уведомление об изменении workspace.** Это НЕ «observer vs
   `populate()`»: `populate()` ортогонален — это способ перерисовки, его можно
   звать по событию. Реальный выбор — где живёт уведомление:
   - **UI-шина** (`RefreshBus.subscribe(layer)`/`notify(layer)`) на слое app
     (НЕ в `Navigator`) — низкая цена, страницы почти не меняются;
   - **явный контроллер/колбэк** `refresh(layer)`, протаскиваемый в страницы —
     явнее и тестируемее, но больше правок.
   Старый `Folder._observers` не возвращаем: он прибит к stateful `Folder`,
   который удаляется. **Решение отложено до фазы 3/4**: адаптер фазы 3
   реализует `refresh_folder(type)` поверх нового слоя, потребители не
   меняются, а выбор делается на реальном коде.
3. ~~**Корни:**~~ РЕШЕНО: один workspace с подпапками, как сейчас.
4. ~~**Настройки:**~~ РЕШЕНО: оставляем наши `History.py`/`Config.py`,
   `settings.py` из Wave2D не переносим.
5. **IO моделей:** отдельный `storage.py` (рекомендуется) или методы на самих
   моделях?
6. **`FolderItem.comment`:** оставляем вью-модель или отказываемся от
   комментария?
7. **Выделение при `populate()`:** перестройка tree сбрасывает выбранную
   строку. Сохраняем выделение по ключу (нужно, напр., после сохранения
   комментария в `races`) или, как в Wave2D, не сохраняем?

## Связь

- Дизайн фазы 2: [`navigator-phase-2-design.md`](navigator-phase-2-design.md).
- Дизайн фазы 3: [`model-layers-phase-3-design.md`](model-layers-phase-3-design.md)
  (вариант B — выбран) и [`storage-adapter-phase-3-design.md`](../storage-adapter-phase-3-design.md)
  (вариант A — альтернатива)
- Дизайн фазы 4: [`consumer-migration-phase-4-design.md`](consumer-migration-phase-4-design.md)
  (вариант B, предпочтительный).
- Внешний образец: `D:\Code\Wave2D\wave2d-visualizer\src\common`
  (`navigator.py`, `settings.py`, `fsprobe.py`, `shell.py`, `wsl.py`).
- `AGENTS.md` — карта кода, конвенции, «Активная vs устаревшая реализация».
- `legacy-duplicate-modules.md` — похожая тема «мёртвых дублей».
- `done/model-factory-workspace-api.md`, `done/spectrum-v1-location-path.md` —
  проблемы сняты новым API (закрыты в фазе 4).
