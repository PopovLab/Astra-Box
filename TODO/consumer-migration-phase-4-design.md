# Фаза 4: миграция потребителей на `WorkspaceAdapter`

Статус: `[ ]` — дизайн на согласовании. Родительская тема —
[`src-astra-box-navigator.md`](src-astra-box-navigator.md).
Опирается на фазу 3B — [`model-layers-phase-3-design.md`](model-layers-phase-3-design.md).

## Решения, зафиксированные юзером

1. **Стратегия** — адаптер совместимости (`workspace_compat.py`) + постепенная
   замена потребителей по одному. Observer на время миграции остаётся внутри
   адаптера.
2. **Дизайн** — отдельным файлом (этот документ).
3. **Q7 (выделение)** — при `populate()` сохраняем выделение по ключу.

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
| 1 | `App.py` | `WorkSpace(...)` → `WorkspaceAdapter(WorkspaceNavigator(...))` |
| 2 | `Window.py` | 6 обращений `work_space.*` — API уже совпадает |
| 3 | `Pages/*` | `folder_item.*`, `folder.attach`, `refresh_folder` |
| 4 | `Views/*` | observer → `populate()`; реестр вьюх в `RackFrame` |
| 5 | `Models/ModelFactory.py` | разбор на `nav.*` + UI-удаление |
| 6 | `RaceZip.py`, `Kernel.py` (legacy) | `load_model`/`folder_content` → адаптер |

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

| Функция | Куда |
|---|---|
| `load(folder_item)` | `nav.load(path)` (или `nav.layer_for(kind).load(name)`) |
| `get(kind, name)` | `nav.layer_for(kind).load(name)` |
| `get2(kind, name)` | `nav.layer_for(kind).items()` + `load` |
| `random_name` | переехал в `workspace_layers.new_name()` |
| `create_spectrum_model(type)` | `nav.create('SpectrumModel', type)` |
| `create_model(kind)` | `nav.create(kind)` (frtc/spectrum) |
| `clone_model(model)` | `model.rename()` + `nav.save` (без UI) |
| `delete_model(model)` | **UI-фаза**: `confirm` + `nav.layer_for(kind).delete(name)` + `refresh_folder` |

После шага 5 модуль `ModelFactory.py` можно удалить (в фазе 5), предварительно
убедившись, что ни один импорт не остался (`grep -r ModelFactory AstraBox`).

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

`AstraBox/Kernel.py` — **устаревший** (см. `AGENTS.md`), в фазе 4 достаточно
поправить импорт/тип, глубоко не трогать; удаление — фаза 5.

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
  потребителей (кроме самого файла `WorkSpace.py`);
- **ручной прогон GUI**: открыть workspace → создать/переименовать/удалить
  модель каждого типа (`exp/equ/sbr/rt/frtc/spectrum`), выбрать её в списке;
  в `races` сохранить комментарий и убедиться, что выделение сохранилось;
  запустить расчёт (нужен WSL/ASTRA).

## Открытые вопросы

1. Вопросы Q2 (`RefreshBus` vs callback), Q6 (`comment`), Q7 (выделение) —
   ЗАКРЫТЫ: `RefreshBus` не делаем, `comment` оставляем в адаптере, выделение
   сохраняем.
2. `delete_model` в шаге 5 — выносить в отдельный модуль UI
   (`Views/ModelActions.py`) или в `Window`? Предлагаю в `Window` (там уже
   `save_model`), чтобы не плодить слой.
3. `smoke_test.py` обходит `AstraBox`/`core`, но **не** `src/astra_box` —
   расширить его в фазе 5 (или уже в фазе 4, раз пакет стал рабочим).
