# Фаза 3: дизайн `storage.py` + адаптер совместимости

Статус: `[ ]` — дизайн на согласовании. Родительская тема —
[`src-astra-box-navigator.md`](done/src-astra-box-navigator.md).

## Цель фазы

Два новых модуля **рядом** со старым кодом, никуда не подключённые (старый
`AstraBox.WorkSpace` продолжает работать как есть):

1. `src/astra_box/storage.py` — IO моделей: знает *какой класс* и *куда*.
   Без UI, без observer, без `messagebox`.
2. `src/astra_box/workspace_compat.py` — **адаптер** старого API `WorkSpace`
   (duck-typing: `folder()`, `FolderItem`, `attach/raise_event`,
   `refresh_folder`) поверх `WorkspaceNavigator` + `Storage`. Нужен, чтобы в
   фазе 4 переключать потребителей по одному без правки их кода.

Реализация — в фазе 3; **включение** адаптера в `WorkSpace` — только фаза 4.

## Три слоя (кто что знает)

| Слой | Знает | Не знает |
|---|---|---|
| `WorkspaceNavigator` (фаза 2) | пути и ФС | модели, IO, события, UI |
| `Storage` (фаза 3) | путь + класс модели + метод IO | observer, UI, `messagebox` |
| `WorkspaceAdapter` (фаза 3) | публичный API старого `WorkSpace` | (временно знает UI: refresh-событие и `messagebox`) |

Правило: **UI/observer в фазе 3 живёт только в адаптере** и является
переходным, пока фаза 4 не заменит его на `populate()` / шину обновления.

## `storage.py`

### Диспетчеризация по расширению

Копия таблицы из `AstraBox/WorkSpace.py:133` (`_models`) + `RaceModel` из
`ModelFactory.load`:

```
.exp       -> ExpModel      / kind 'ExpModel'
.equ       -> EquModel      / kind 'EquModel'
.f, .f90   -> SbrModel      / kind 'SbrModel'
.rt        -> RTModel       / kind 'RTModel'
.frtc      -> FRTCModel     / kind 'FRTCModel'
.spm       -> SpectrumModel (v2) / kind 'SpectrumModel'
.zip       -> RaceModel     / kind 'RaceModel'
```

Обратная таблица `kind -> слой` (для `folder()/get_path()`):

```
'ExpModel'      -> nav.exp
'EquModel'      -> nav.equ
'SbrModel'      -> nav.sbr
'RTModel'       -> nav.rt
'FRTCModel'     -> nav.frtc
'SpectrumModel' -> nav.spectrum
'RaceModel'     -> nav.races
```

### Вопрос 5: `storage.py` vs методы моделей — **предложение**

Не переносить (де)сериализацию из моделей в storage. Оставить:

- `from_file` / `construct` / `get_dump` / `save` — у pydantic-моделей
  (`FRTCModel`, `SpectrumModel`);
- `from_file` / `save_to_file` — у текстовых (`ExpModel`, `EquModel`,
  `SbrModel`);
- `RTModel.load()` / `get_text()`, `RaceModel.load()` — как есть.

`Storage` — **тонкий диспетчер**: решает, *какой* метод вызвать и по *какому*
пути. Причина: модели уже несут свой формат (разный: json-dump vs сырой текст
vs zip), полный перенос = переписать все модели + сломать сериализацию
`race_data.zip`. Если хотите «всё IO в storage» — это отдельный, более крупный
рефакторинг модели; по умолчанию **нет**.

Разнородность API, которую storage обязан сохранить:

- `ExpModel/EquModel/SbrModel.from_file` → **голая модель**;
- `FRTCModel.from_file`, `SpectrumModel.from_file` декорированы `@safe` →
  **`Result`** (см. `RaceZip.py:114-118` — там именно `Result`);
- `RaceModel.load(path)` — classmethod, читает zip.

### Черновик API

```python
class Storage:
    def __init__(self, nav: WorkspaceNavigator) -> None: ...

    # --- пути ---
    def layer(self, kind: str) -> LayerNavigator      # kind -> nav.<layer>
    def path_for(self, kind: str, name: str) -> Path  # <layer>/<name>

    # --- модели ---
    def load_model(self, file_name) -> Any
        """Как старый WorkSpace.load_model: dispatch по расширению.
        Относительное имя резолвится в нужный слой; абсолютный путь — как есть.
        Неизвестное расширение -> Exception (как сейчас)."""
    def load_by_kind(self, kind: str, name: str) -> Any        # = ModelFactory.get
    def iter_by_kind(self, kind: str, pattern: str) -> Iterator  # = ModelFactory.get2
    def save_model(self, model) -> Path
        """FRTCModel/SpectrumModel -> model_dump_json в <layer>/<name>.<ext>;
        текстовые -> save_to_file. Возвращает записанный путь."""

    # --- task / readme / служебное ---
    def load_last_task(self) -> Task
    def save_last_task(self, task: Task) -> None
    def read_readme(self) -> str
    def help_path(self) -> Path
    def temp_dir(self, name: str) -> Path
    def spectrum_data_path(self, fn: str) -> Result[Path, str]
    def load_spectrum_data(self, spectrum_model) -> Result
```

`load_spectrum_data` — копия логики `WorkSpace.load_spectrum_data`
(`gauss_spectrum` → `get_spectrum_data()`, иначе `spectrum_data_path(...)` →
`load_spectrum_data(base)`).

### Маппинг «старый IO → storage»

| `WorkSpace` (сейчас) | `Storage` |
|---|---|
| `load_model` | `load_model` |
| `save_model` (frtc/spm) | `save_model` (все виды) |
| `get_last_task` / `save_last_task` | `load_last_task` / `save_last_task` |
| `get_ReadMe` | `read_readme` |
| `get_help_path` | `help_path` |
| `temp_folder_location` | `temp_dir` |
| `get_spectrum_dat_file_path` | `spectrum_data_path` |
| `load_spectrum_data` | `load_spectrum_data` |
| `ModelFactory.load` | `load_model` (без `FolderItem`) |
| `ModelFactory.get` / `get2` | `load_by_kind` / `iter_by_kind` |

## `workspace_compat.py` — адаптер

### Назначение

Старый `Window`/`RackFrame`/`ListView`/`TableView`/`Pages`/`RaceZip` видят
объект с API `WorkSpace` (и `Folder`, `FolderItem`). Адаптер реализует этот API
поверх `WorkspaceNavigator` + `Storage`. Потребитель не меняется — меняется
только то, что ему передали (`App.create_window` → фаза 4).

### Публичный контракт адаптера (собран grep'ом по потребителям)

`WorkspaceAdapter`:

| Метод/атрибут | Кто использует |
|---|---|
| `.location -> str` | `Window.title` |
| `.kind = 'basic_transport'` | (пока никто, для совместимости) |
| `.folders -> list[FolderAdapter]` | `RackFrame` |
| `.folder(content_type) -> FolderAdapter\|None` | `RackFrame`, `RaceZip`, `ModelFactory` |
| `.folder_content(content_type) -> dict\|None` | `RunAstraPage`, `RaceZip` |
| `.get_folder_content_list(content_type) -> list[str]` | `RunAstraPage` |
| `.get_path(content_type, sub=None) -> Path` | `Window`, `RunAstraPage`, Kernel-legacy |
| `.save_model(model)` | `Window`, `FRTCPage` |
| `.load_model(file_name)` | `ExpPage`, `TextPage`, `RaceZip` |
| `.refresh_folder(content_type)` | `Window`, `FRTCPage`, `TextPage`, `RayTracingPage`, `RunAstraPage`, `TextView` |
| `.get_last_task()/.save_last_task()` | `RunAstraPage` |
| `.join_path(*parts) -> Result[Path,str]` | `RaceZip`, plots, `SpectrumView`, Kernel-legacy |
| `.path -> Result[Path,str]` | (legacy, сохранить) |
| `.get_help_path() -> Path` | `Window` |
| `.get_ReadMe() -> str` | `ReadMePage` |
| `.temp_folder_location(tmp) -> Result` | `TrajectoryTabView` |
| `.get_spectrum_dat_file_path(fn) -> Result` | `SpectrumView` |
| `.load_spectrum_data(model) -> Result` | `RaceZip` |

`FolderAdapter`:

| Элемент | Кто использует |
|---|---|
| `.title`, `.content_type`, `.tag` | `RackFrame`, `ListView`, `TableView` |
| `.location` (имя подпапки) | внутри |
| `._content: dict[str, FolderItemAdapter]` | `ListView`, `TableView` |
| `.attach/.detach/.raise_event` | `ListView`, `TableView` |
| `.populate()` | внутри |
| `.generator(pattern)` | `RaceZip` (`folder.generator(task.exp)`) |
| `.refresh()` | `refresh_folder` |
| `.remove(item) -> bool` | `FolderItemAdapter.remove` |

`FolderItemAdapter`:

| Элемент | Кто использует |
|---|---|
| `.name`, `.path` | везде |
| `.comment` | `TableView`, `RacePage` (`folder_item.comment = cmt`) |
| `.model_kind` (= content_type) | `Window.show_FolderItem` |
| `.parent` | `FolderItemAdapter.remove/save_model` |
| `.on_update: Callable\|None` | `TableView`, `RacePage` |
| `.remove() -> bool` | `ExpPage`, `FRTCPage`, `TextPage`, `RayTracingPage`, `RacePage`, `SpectrumPage` |
| `.save_model(model)` | `FRTCPage`, `SpectrumPage` |
| `.delete_file() -> bool` | внутри `remove` |

### Observer в адаптере (вопрос 2 — всё ещё отложен)

`FolderAdapter` **воспроизводит старый observer 1:1**: `_observers` +
`attach/detach/raise_event`. Это временный мост для `ListView`/`TableView`,
пока фаза 4 не заменит его на `populate()`. `refresh_folder(kind)` →
`folder.refresh()` → `populate()` + `raise_event('itemsRefresh')`.

Новой архитектуры уведомлений в фазе 3 **не вводим**.

### `messagebox` (вопрос риска)

`FolderAdapter.remove` временно оставляет `tkinter.messagebox` (как сейчас),
но подтверждение вынесено в параметр конструктора:

```python
class WorkspaceAdapter:
    def __init__(self, nav, *, confirm: Callable[[str], bool] | None = None):
        # confirm=None -> tkinter.messagebox (для GUI);
        # в тестах/smoke -> своя функция, дисплей не нужен.
```

Техдолг помечаем: в фазе 4 диалог уезжает в UI.

### Отличия от старого `WorkSpace` (осознанные)

1. **Список файлов слоя** фильтруется навигатором по расширению слоя
   (`.exp`, `.equ`, …), а старый `populate` брал `glob('*.*')` (любой файл с
   точкой). Т.е. посторонний `readme.txt` в `exp/` новый UI не покажет. Это
   намеренное ужесточение; фиксируем в тестах.
2. `_models`/`ModelFactory` больше не нужны адаптеру — dispatch в `Storage`.
3. Кэша `_content` нет; `populate()` перечитывает ФС (десятки файлов).

### Вопрос 6 (`comment`) и 7 (выделение)

- **6.** `comment` в фазе 3 живёт в `FolderItemAdapter` (читать zip-comment, как
  сейчас). Переезд во вью-модель — фаза 4.
- **7.** Выделение при `populate()` фаза 3 не трогает: адаптер сохраняет
  текущее поведение (ListView сбрасывает, TableView перестраивает).

## Файлы и имена

- `src/astra_box/storage.py`
- `src/astra_box/workspace_compat.py` — **предлагаемое имя** адаптера
  (альтернативы: `navigator_adapter.py`, `compat/workspace.py`).

## Тесты (headless)

`tests/test_storage.py`:

- dispatch `load_model` по каждому расширению (кроме `.rt`/`.zip`, если тянут
  тяжёлые зависимости — проверить);
- `save_model` round-trip для FRTCModel/SpectrumModel (json), для текстовых
  (`save_to_file`);
- `load_by_kind` / `iter_by_kind`;
- `load_last_task` / `save_last_task` round-trip (Task);
- `read_readme` (есть/нет), `help_path`, `temp_dir`;
- `spectrum_data_path`: абсолютный / относительный / несуществующий → `Result`;
- `load_spectrum_data`: `gauss_spectrum` и файл.

`tests/test_workspace_adapter.py` (с `confirm=lambda _: True`, без дисплея):

- `.location`, `.folders` (7), `folder/get_path/get_folder_content_list`;
- наполнение `_content`, `generator(pattern)`;
- `attach` + `refresh_folder(kind)` → observer вызван;
- `FolderItemAdapter.save_model` (переименование + parent.refresh);
- `remove()` через `confirm`;
- делегирование `load_model`, `get_ReadMe`, `help_path`, `join_path`,
  `temp_folder_location`.

## Риски

1. **`load_model` неоднороден** (`Result` для frtc/spm, модель для прочих) —
   адаптер обязан сохранить. Унификация (`load_typed -> Result`) — фаза 4
   вместе с правкой `RaceZip`.
2. **`generator(pattern)`** — старый использует `Path.glob`; в адаптере
   воспроизвести через `fnmatch` по `layer.names()`, чтобы `generator(task.exp)`
   (точное имя) и `generator(model_name)` работали.
3. **`messagebox`** в адаптере — временно, параметр `confirm`.
4. **Расширения vs `glob('*.*')`** — ужесточение списка, см. «Отличия».
5. **`join_path`**: адаптер отдаёт `Result` (нужно `SpectrumView`, plots),
   хотя навигатор отдаёт простой `Path`.

## Открытые вопросы

1. **Вопрос 5** — подтверждаем «storage = диспетчер, модели держат формат» (по
   умолчанию да) или всё IO переносим в storage (крупнее)?
2. **Имя модуля адаптера** — `workspace_compat.py` (или иное)?
3. Нужен ли в адаптере `.kind` вообще (сейчас никто не читает)?
