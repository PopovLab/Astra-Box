# Фаза 4: миграция потребителей на `WorkspaceAdapter`

Статус: `[x]` — фаза 4 завершена (шаги 1–6). Родительская тема —
[`src-astra-box-navigator.md`](src-astra-box-navigator.md).
Опирается на фазу 3B — [`model-layers-phase-3-design.md`](model-layers-phase-3-design.md).

## Решения, зафиксированные юзером

1. **Стратегия** — адаптер совместимости (`workspace_compat.py`) + постепенная
   замена потребителей по одному. Observer на время миграции остаётся внутри
   адаптера.
2. **Дизайн** — отдельным файлом (этот документ).
3. **Q7 (выделение)** — при `populate()` сохраняем выделение по ключу.
4. **`delete_model`** — остаётся per-page (`FRTCPage`/`RayTracingPage`/
   `SpectrumPage`/`RacePage`), новый UI-модуль (`Views/ModelActions.py`) **не
   заводим**.
5. **`smoke_test.py`** — расширяем на `src/astra_box` в шаге 1 фазы 4.
6. **Баг Clone в `SpectrumPage`** — чиним в фазе 4 (шаг 3).
7. **Legacy `Kernel.py`** — в фазе 4 **не трогаем** (удаление — фаза 5).

## Прогресс

- [x] Шаг 1: `App.py` → `WorkspaceAdapter`; `main.py` — временный bootstrap
      `src` в `sys.path` (editable-установка `astra_box` — фаза 5);
      `tools/smoke_test.py` обходит `astra_box` (+ проверки навигатора/
      адаптера). Ветка «нет истории» вместо сломанного `WorkSpace()` теперь
      открывает диалог выбора папки.
- [x] Шаг 2: `Window.py` — импорт и тип-хинт `WorkSpace` → `WorkspaceAdapter`.
      Сами вызовы `work_space.*` (`location`/`save_model`/`refresh_folder`/
      `get_help_path`) уже совпадали с адаптером — правок не потребовали.
- [x] Шаг 3: `Pages/*` + `Views/TextView`.
      - удалены 5 мёртвых `import AstraBox.WorkSpace` — `ExpPage`, `TextPage`,
        `RayTracingPage`, `ReadMePage`, `RunAstraPage` (ни один не использовался);
      - `RacePage.save_comment`: вместо `folder_item.on_update()` дёргает
        `work_space.refresh_folder('RaceModel')` напрямую;
      - `SpectrumPage.clone_model` **починен**: был `App.clone_model` →
        `AttributeError`; теперь зеркалит `FRTCPage` (`rename()` → `save_model`
        → `refresh_folder(type(model).__name__)`);
      - `Views/TextView`: мёртвые `clone`/`delete` (никем не вызывались,
        а `clone` звал несуществующий `self.save()`) удалены вместе с
        неиспользуемыми импортами `ModelFactory`/`RootModel`/`WorkSpace`.
- [x] Шаг 4: `Views/*` — observer → `populate()` + реестр вьюх.
      - `WorkspaceAdapter.register_refresh(content_type, handler)` +
        `FolderAdapter._notify_refresh` (событие `itemsRefresh`/`itemsRemoved`
        + UI-handler); `attach`/`raise_event` оставлены для совместимости, но
        вьюхи в них больше не нуждаются;
      - `RackFrame` строит `self.views: {content_type: ListView|TableView}` и
        регистрирует `view.update_tree` в адаптере;
      - `ListView`/`TableView` — убраны `folder.attach(self.folder_handler)` и
        `folder_handler`; `TableView` больше не пишет `vi.on_update`;
      - Q7: `Views/TreeSelection.py` (`selected_text`/`restore_selection`) —
        выделение переживает перерисовку;
      - `SummaryView`/`TaskListView`/`SpectrumView` — убраны мёртвые импорты
        `WorkSpace`/`ModelFactory`;
      - `SpectrumView_v1.FileSourcePanel` — `WorkSpace.get_location_path()` →
        `winfo_toplevel().work_space.join_path('spectrum_data')` (первая точка
        бага `spectrum-v1-location-path`; вторая — `SpectrumModel_v1`, шаг 5).
- [x] Шаг 5: `ModelFactory` распущен на `nav.*`; `_v1`-заглушка.
      - `Window.py`: `ModelFactory.create_model('FRTCModel')` →
        `self.work_space.nav.create('FRTCModel')`;
        `create_spectrum_model(t)` → `nav.create('SpectrumModel', t)`;
        `load(folder_item)` → `nav.load(folder_item.path)`.
      - `RaceZip.py`: `ModelFactory.get('RTModel', task.rt)` →
        `work_space.nav.layer_for('RTModel').load(task.rt)`.
      - Удалены мёртвые `import ModelFactory` — `ExpPage`, `TextPage`,
        `RacePage`, `RayTracingPage`, `SpectrumPage`, `Views/ExtraRaceView`.
      - `SpectrumModel_v1.get_file_path`: вместо `WorkSpace.get_location_path()`
        — заглушка `NotImplementedError` («формат `_v1` не поддерживается»).
        Сам `_v1` **заморожен** (вариант A), удаление — фаза 5.
      - Удалены мёртвые `import WorkSpace` — `Dialogs/Setting`,
        `Dialogs/PlotSettingDialog`, `RaceTab/LHCDRadialPlot`,
        `RaceTab/TrajectoryTabView`, `ToolBox/RadialDataPlot`,
        `ToolBox/RadialDCPlot` (все — только закомментированные использования).
      - `ModelFactory.py` пока лежит: его импортирует legacy `Kernel.py`
        (в фазе 4 не трогаем — решение 7). Удаление — фаза 5.
- [x] Шаг 6: `RaceZip.py` — тип-хинт и импорт `WorkSpace` → `WorkspaceAdapter`
      (`create_race_zip`/`prepare_task_zip`); удалены мёртвые импорты
      `EquModel`/`ExpModel`. Тело уже использовало duck-typed API адаптера.

### Итог

Реальный код больше не пользуется `AstraBox/WorkSpace.py`. Остались только
легаси без вызовов: `Kernel.py`, `ModelFactory.py` (удаление — фаза 5) и сам
`WorkSpace.py`.

## Цель

Реальный код перестаёт пользоваться `AstraBox/WorkSpace.py`. Все потребители
ходят в `WorkspaceAdapter` (или напрямую в `WorkspaceNavigator`). Умирают:

- `Folder._observers` / `attach` / `detach` / `raise_event` / `refresh()`;
- `FolderItem.on_update`;
- `ModelFactory.load/get/get2/create_model/delete_model`;
- `FolderItem.save_model` / `Folder.remove` как единственный путь правки FS.

Старый `WorkSpace.py` пока **остаётся лежать на диске** (удаление — фаза 5),
но никем не импортируется. Так фаза 4 обратима одним `git revert`.

## Точка входа и проводка

`AstraBox/App.py:create_window`:

```python
# было
work_space = WorkSpace.WorkSpace(work_space_location)
window = Windows(self, work_space)

# станет
from astra_box.workspace_layers import WorkspaceNavigator
from astra_box.workspace_compat import WorkspaceAdapter

nav = WorkspaceNavigator(work_space_location)   # + nav.ensure() внутри адаптера
ws  = WorkspaceAdapter(nav)                      # confirm по умолчанию = messagebox
window = Windows(self, ws)
```

`WorkspaceAdapter` duck-typed повторяет публичный API `WorkSpace`, поэтому
`Window`/`Pages`/`Views` можно мигрировать по одному, не ломая остальные.

## Порядок миграции (каждый шаг — отдельный зелёный коммит)

Автоматика на каждом шаге: `compileall -q AstraBox core src main.py`,
`pytest tests`, `tools/smoke_test.py`. GUI-проверка — вручную.

| Шаг | Файл(ы) | Суть |
|---|---|---|
| 1 | `App.py`, `tools/smoke_test.py` | `WorkSpace(...)` → `WorkspaceAdapter(WorkspaceNavigator(...))`; smoke обходит `src/astra_box` |
| 2 | `Window.py` | 6 обращений `work_space.*` — API уже совпадает |
| 3 | `Pages/*` | `folder_item.*`, `folder.attach`, `refresh_folder` |
| 4 | `Views/*` | observer → `populate()`; реестр вьюх в `RackFrame` |
| 5 | `Models/ModelFactory.py` | разбор на `nav.*`; `delete` остаётся в страницах |
| 6 | `RaceZip.py` | `load_model`/`folder_content` → адаптер (legacy `Kernel.py` не трогаем) |

## Детали по файлам

### 1. `App.py`

Заменить импорт `AstraBox.WorkSpace as WorkSpace` на адаптер и обернуть
создание. `History.get_last()` / `History.add_new()` не трогаем (решение 4
родительской темы).

### 2. `Window.py`

| Строка | Сейчас | Станет |
|---|---|---|
| 64 | `work_space.location` | без изменений (адаптер отдаёт `str(root)`) |
| 119/125 | `work_space.save_model(model)` | без изменений (делегирует в `nav.save`) |
| 120/126 | `work_space.refresh_folder('FRTCModel'/'SpectrumModel')` | без изменений (адаптерный `refresh_folder`) |
| 136 | `work_space.get_help_path()` | без изменений |

Правок почти нет — только импорт/тип. Проверить, что после создания FRTC/
Spectrum из «пустого» workspace папки `frtc`/`spectrum` появляются (адаптер
создаёт их в `nav.save` → `layer.ensure()`).

### 3. `Pages/*`

- `ExpPage`, `FRTCPage`, `RayTracingPage`, `TextPage`, `TextView` — вызовы
  `work_space.refresh_folder(kind)` остаются (адаптер).
- `folder_item.remove()` / `folder_item.save_model()` — остаются, но ведут в
  `FolderItemAdapter` (удаление уже спрашивает `confirm`).
- `folder_item.comment` — читается `FolderItemAdapter.comment` (zip-comment).
- `RacePage.py:167-168` — `folder_item.on_update` **убираем**: вместо колбэка
  страница дёргает `work_space.refresh_folder('RaceModel')` напрямую.
- `folder.attach/...` в страницах нет — только во вьюхах.
- **Баг:** `SpectrumPage.clone_model` зовёт `App.clone_model(self.model)`, где
  `App` — модуль `AstraBox.App`, а такой функции там нет → `AttributeError`.
  Чиним по образцу `FRTCPage`: `self.model.rename()` +
  `self.folder_item.save_model(...)` + `refresh_folder('SpectrumModel')`.
- `TextView.__init__(master, model, state)` **не получает `folder_item`** —
  только `model`. Его `delete`/`clone` (сейчас через
  `ModelFactory.delete_model`) переводим на адаптер:
  `work_space = self.winfo_toplevel().work_space` +
  `nav.layer_for(model_kind).delete(name)` (проверить, что у текстовых моделей
  есть `model_kind`).

### 4. `Views/*` — смерть observer

Observer прибит к stateful `Folder`; в новой модели `FolderAdapter` живёт
только внутри адаптера, поэтому:

- `ListView.__init__` (`folder.attach(self.folder_handler)`): подписку и
  `folder_handler` убрать. `update_tree()` остаётся, читает
  `self.folder._content` (поле `FolderAdapter._content` сохранено).
- `TableView.__init__` — аналогично; убрать `folder_item.on_update = ...`
  (`TableView.py:89-90`) и обернуть удаление ноды (`TableView.py:92-98`).
- Чтобы вьюхи можно было перерисовать без observer, `RackFrame.compose_ui`
  заводит **реестр** `self.views: dict[str, ListView | TableView]`
  (`content_type` → вьюха). Тогда `refresh_folder(kind)` в `Window`/адаптере
  может звать `rack.views[kind].update_tree()`.

Вариант «UI-шина `RefreshBus`» (вопрос 2) **не делаем** — минимизируем правки;
если позже понадобится, добавим поверх реестра.

### 5. `Models/ModelFactory.py` — распад

Реальная площадь (проверено grep):

| Функция | Кто зовёт | Куда |
|---|---|---|
| `load(folder_item)` | `Window.py:165` (только RTModel) | `nav.load(folder_item.path)` |
| `get(kind, name)` | `RaceZip.py:94` (RTModel) | `nav.layer_for('RTModel').load(name)` |
| `create_model('FRTCModel')` | `Window.py:118` | `nav.create('FRTCModel')` |
| `create_spectrum_model(t)` | `Window.py:124` | `nav.create('SpectrumModel', t)` |
| `delete_model(model)` | только `Views/TextView.py:95` | адаптер (см. шаг 3) |
| `create_model('exp'/'equ'/'sbr')` | не вызывается | не переносим |
| `clone_model(model)` | не вызывается (мёртв) | не переносим |
| `get2(kind, name)` | не вызывается (мёртв) | не переносим |
| `random_name()` | `create_*` | уже есть `workspace_layers.new_name()` |

Страничные `delete_model`/`clone_model` (`FRTCPage`/`RayTracingPage`/
`SpectrumPage`/`RacePage`) через `ModelFactory` **не идут** — остаются на месте.

После шага 5 `ModelFactory.py` удаляется в фазе 5, когда
`grep -rn ModelFactory AstraBox` пуст.

### 6. `RaceZip.py` и legacy `Kernel.py`

`RaceZip` уже почти готов (использует `is_successful`). Отличия адаптера:

- `work_space.join_path('race_data.zip')` → `WorkspaceAdapter.join_path` (есть);
- `work_space.folder('ExpModel')` → `FolderAdapter` (есть);
- `folder.generator(task.exp)` → `FolderAdapter.generator` (есть);
- `work_space.load_model(...)` → `nav.load`; для `.frtc`/`.spm` результат —
  `Result` (`@safe`), для остальных — голая модель. `RaceZip.py:114` (`task.frtc`)
  и `:118` (`task.spectrum`) уже работают с `Result`; проверить `:90` (`equ`)
  и `:84` (`exp`) — там голая модель.
- `work_space.folder_content('SbrModel').items()` → `FolderAdapter._content`.

`AstraBox/Kernel.py` — **устаревший** (см. `AGENTS.md`) и реально мёртв: зовёт
несуществующую `ModelFactory.prepare_task_zip`. В фазе 4 его **не трогаем**
вообще; удаление — фаза 5.

## Q7 — сохранение выделения

`ListView.update_tree` / `TableView.update_tree` перестраивают `Treeview` и
теряют выделение. Решение: перед `delete(*items)` запомнить текущий ключ
(`item.name`), после `insert(...)` восстановить `selection_set` и прокрутить
(`see`). Ключ — имя файла (совпадает с `FolderItemAdapter.name`).

Особенно важно для `races`: после сохранения комментария (`RacePage`) список
перерисовывается и выделённая строка не должна слетать.

## Унификация `load_model` — вне фазы 4

Неоднородность (`голая модель` vs `Result` у `@safe`-моделей) сохраняется как
есть: адаптер отдаёт ровно то, что отдаёт слой. Введение `load_typed -> Result`
для всех — **фаза 5**, вместе с полной правкой `RaceZip`.

## Риски

1. **Нет headless-проверки GUI.** Автоматика ловит только импорты и доменную
   логику; «не перерисовалось / слетело выделение» — только вручную.
2. **Observer умирает молча.** Если забыть завести реестр в `RackFrame` и/или
   подменить `refresh_folder` на вызов вьюхи, списки не будут обновляться.
3. **Пути `task.exp`/`task.equ`/`task.frtc`** — относительные имена; `nav.load`
   резолвит их в папке слоя. Если в старом коде где-то передавался
   относительный путь от корня — проверить (`RaceZip`).
4. **`RackFrame.compose_ui`** сейчас не хранит вьюхи — вводим реестр; следить,
   чтобы индексы `grid_index` не поехали.
5. **Гонка `TableView.py:92-98`** при удалении ноды — не чинить в фазе 4, но
   обернуть в try/except, чтобы не падало.
6. **`messagebox`** остаётся в адаптере (переходно) — окончательный перенос в UI
   только если решим в фазе 5.

## DoD фазы 4

- `compileall -q AstraBox core src main.py` → 0;
- `pytest tests` → все зелёные;
- `tools/smoke_test.py` → `ALL OK`;
- `grep -rn "AstraBox.WorkSpace\|import WorkSpace" AstraBox` не находит
  потребителей, кроме легаси (`WorkSpace.py`, `Kernel.py`, `ModelFactory.py` —
  удаление в фазе 5) и `RaceZip.py` (только тип-хинт, шаг 6);
- **ручной прогон GUI**: открыть workspace → создать/переименовать/удалить
  модель каждого типа (`exp/equ/sbr/rt/frtc/spectrum`), выбрать её в списке;
  в `races` сохранить комментарий и убедиться, что выделение сохранилось;
  запустить расчёт (нужен WSL/ASTRA).

## Открытые вопросы — ЗАКРЫТЫ

1. Q2 (`RefreshBus` vs callback), Q6 (`comment`), Q7 (выделение) — `RefreshBus`
   не делаем, `comment` остаётся в адаптере, выделение сохраняем.
2. `delete_model` — остаётся в страницах, новых UI-модулей не заводим.
3. `smoke_test.py` — расширяем на `src/astra_box` в шаге 1 фазы 4.
4. Баг Clone в `SpectrumPage` — чиним в фазе 4 (шаг 3).
5. Legacy `Kernel.py` — в фазе 4 не трогаем; удаление — фаза 5.
