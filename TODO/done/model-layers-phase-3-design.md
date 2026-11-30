# Фаза 3 (вариант B): слои владеют своими моделями

Статус: `[x]` — реализовано (вариант B выбран юзером). Родительская тема —
[`src-astra-box-navigator.md`](src-astra-box-navigator.md).
Альтернатива — [`storage-adapter-phase-3-design.md`](../storage-adapter-phase-3-design.md)
(центральный `Storage`); **оставлена как есть, не удаляется**.

## Идея

`LayerNavigator` уже знает своё расширение (`EXT`) — это половина таблицы
диспетчеризации. Достаточно добавить вторую половину (класс модели и способ её
чтения/записи), и **отдельный `Storage` не нужен**: каждый слой читает и пишет
свою модель сам.

```python
class ExpLayer(ModelLayer):      MODEL = ExpModel;      EXT = ('.exp',)
class FrtcLayer(ModelLayer):     MODEL = FRTCModel;     EXT = ('.frtc',)
class SpectrumLayer(ModelLayer): MODEL = SpectrumModel; EXT = ('.spm',)
class RacesLayer(LayerNavigator): MODEL = RaceModel;    EXT = ('.zip',)
```

Выгода против центрального `Storage`:

- нет `_models`-таблицы и класса-свалки с `match type(model).__name__`;
- разнородность IO (`from_file` vs `construct` vs `save_to_file` vs zip)
  живёт в **своём** слое, а не в общем `match`;
- новый слой = новый класс; `ModelFactory.load/get/get2` умирают;
- читается естественно: `nav.exp.load("x.exp")`, `nav.frtc.save(model)`.

Цена: `LayerNavigator` перестаёт быть «чистыми путями». Компенсация — «чистой»
остаётся **база** (`Navigator`/`LayerNavigator`), а model-aware надстройка
лежит в отдельном модуле.

## Раскладка модулей

| Файл | Содержимое | Импортирует модели? |
|---|---|---|
| `src/astra_box/navigator.py` | `Navigator`, `LayerNavigator` (пути, `exists/ensure/items/names/find/path`) — **без изменений фазы 2** | нет |
| `src/astra_box/workspace_layers.py` | `ModelLayer` + конкретные слои + **фасад `WorkspaceNavigator`** (переехал сюда) | да |
| `src/astra_box/workspace_compat.py` | адаптер старого API `WorkSpace` поверх `WorkspaceNavigator` | (косвенно) |

`src/astra_box` временно импортирует `AstraBox.Models.*` — нормально до фазы 5
(модели переедут). Модели новых зависимостей от `astra_box` не имеют, цикла нет.

## `workspace_layers.py` — model-aware слои

```python
class ModelLayer(LayerNavigator):
    """Слой, который умеет читать/писать свою модель."""

    MODEL: type = None
    KIND: str = ""

    def load(self, name: str | Path) -> Any:
        """По умолчанию: MODEL.from_file(self._resolve(name))."""
    def save(self, model) -> Path:
        """По умолчанию: model.save(path) или model.save_to_file(path)."""
    def create(self) -> Any:
        """Новая пустая модель, где применимо (frtc/spectrum)."""
    def _resolve(self, name: str | Path) -> Path:
        """Абсолютный путь — как есть; иначе self.path(name)."""
```

Конкретные слои (каждый объявляет `MODEL`/`KIND`/`EXT`/`REQUIRED`/`NAME` и
переопределяет IO под свой формат):

| Класс | MODEL | EXT | IO-особенность |
|---|---|---|---|
| `ExpLayer` | `ExpModel` | `.exp` | текст: `from_file` → модель; `save_to_file` |
| `EquLayer` | `EquModel` | `.equ` | текст |
| `SbrLayer` | `SbrModel` | `.f`, `.f90` | текст (много файлов, все пакуются) |
| `RtLayer` | `RTModel` | `.rt` | `RTModel(path=...)`, `load()`/`get_text()` |
| `FrtcLayer` | `FRTCModel` | `.frtc` | json-dump; `from_file` — `@safe` → **`Result`**; `get_dump`/`construct` |
| `SpectrumLayer` | `SpectrumModel` (v2) | `.spm` | json-dump; `from_file` — `@safe` → **`Result`**; `construct_new` |
| `RacesLayer` | `RaceModel` | `.zip` | `RaceModel(path=...)`; `last_task` |

`RacesLayer` дополнительно:

```python
class RacesLayer(LayerNavigator):
    EXT = ('.zip',)
    REQUIRED = True
    def load_last_task(self) -> Task: ...
    def save_last_task(self, task: Task) -> None:
        """<races>/last_task = task.dump()."""
```

## `WorkspaceNavigator` — типизированный фасад

```python
class WorkspaceNavigator:
    def __init__(self, root: str | Path) -> None:
        self.root = Path(root).expanduser()
        self.exp      = ExpLayer(self.root / "exp")
        self.equ      = EquLayer(self.root / "equ")
        self.sbr      = SbrLayer(self.root / "sbr")
        self.rt       = RtLayer(self.root / "ray_tracing")
        self.frtc     = FrtcLayer(self.root / "frtc")
        self.spectrum = SpectrumLayer(self.root / "spectrum")
        self.races    = RacesLayer(self.root / "races")

    def layers(self) -> list[LayerNavigator]: ...
    def ensure(self) -> "WorkspaceNavigator": ...   # только REQUIRED
    def is_workspace(self) -> bool: ...

    # kind/ext -> слой
    def layer_for(self, kind: str) -> ModelLayer: ...
    def layer_for_ext(self, ext: str) -> ModelLayer: ...

    # операции над моделью (замена WorkSpace.save_model/load_model + ModelFactory)
    def load(self, file_name: str | Path) -> Any: ...
    def save(self, model) -> Path: ...
    def create(self, kind: str, *args, **kwargs) -> Any: ...

    # сервисное (уже было в фазе 2)
    def tmp(self, name) -> Path
    def spectrum_data_dir(self) -> Path
    def doc_dir(self) -> Path
    def help_path(self) -> Path
    def readme_path(self) -> Path
    def read_readme(self) -> str
    def load_spectrum_data(self, spectrum_model) -> Result
```

`layer_for(kind)` — обратная таблица `kind -> слой`:
`'ExpModel' -> exp`, `'EquModel' -> equ`, `'SbrModel' -> sbr`,
`'RTModel' -> rt`, `'FRTCModel' -> frtc`, `'SpectrumModel' -> spectrum`,
`'RaceModel' -> races`.
`layer_for_ext(ext)` — для `load_model(file_name)`, где известен только `ext`.

## Что НЕ слой

Не всё является моделью слоя — эти вещи остаются на фасаде/в UI:

| Сущность | Где |
|---|---|
| `Task` / `last_task` | метод `RacesLayer` (её служебный файл) |
| `README`, `help`, `doc`, `tmp`, `spectrum_data` | сервисные методы фасада (фаза 2) |
| `load_spectrum_data` | фасад (нужны `spectrum_data_dir()` + метод модели) |
| **delete** | подтверждение — UI; сам FS-delete — метод слоя (`delete(name)`) |
| **clone** | `model.rename()` + `save` (фасад), без UI |
| `create_model` frtc/spectrum | `create(kind)` фасада → `FrtcLayer/SpectrumLayer.create()` |

`ModelFactory` в итоге распадается: `load/get/get2/create` → слои/фасад,
`delete_model` (FS+`messagebox`+`refresh_folder`) → UI фазы 4.

## Адаптер `workspace_compat.py`

Строится **поверх `WorkspaceNavigator`** (без промежуточного `Storage`). Полный
контракт (что отдать старому UI) — тот же, что описан в
[`storage-adapter-phase-3-design.md`](../storage-adapter-phase-3-design.md)
(таблицы `WorkspaceAdapter`/`FolderAdapter`/`FolderItemAdapter`); отличие только
в реализации:

- `WorkspaceAdapter.load_model` → `nav.load(...)`;
- `WorkspaceAdapter.save_model` → `nav.save(...)`;
- `FolderItemAdapter.model_kind` → `nav.layer_for_ext(path.suffix).KIND`;
- `FolderAdapter.populate()` → `nav.layer_for(content_type).names()`;
- `refresh_folder(kind)` → `folder.refresh()` → observer (временно, как в
  варианте A; уезжает в фазу 4).

Observer и `messagebox` — **переходные**, только в адаптере (см. риски).

## Маппинг «старый → новый»

| Сейчас | Станет |
|---|---|
| `WorkSpace.load_model` | `nav.load` |
| `WorkSpace.save_model` | `nav.save` |
| `ModelFactory.load` | `nav.load` / `layer.load` |
| `ModelFactory.get/get2` | `nav.layer_for(kind).load(...)` |
| `ModelFactory.create_model` | `nav.create(kind)` |
| `ModelFactory.delete_model` | UI (фаза 4) + `layer.delete` |
| `WorkSpace.get_last_task/save_last_task` | `nav.races.load_last_task/save_last_task` |
| `WorkSpace.get_ReadMe` | `nav.read_readme` |
| `WorkSpace.get_help_path` | `nav.help_path` |
| `WorkSpace.temp_folder_location` | `nav.tmp` |
| `WorkSpace.get_spectrum_dat_file_path` | `nav.spectrum_data_path`* |
| `WorkSpace.load_spectrum_data` | `nav.load_spectrum_data` |
| `WorkSpace.get_path(kind, sub)` | `nav.layer_for(kind).path(sub)` |
| `WorkSpace.folder_content/get_folder_content_list` | `layer.items()/names()` |

\* `spectrum_data_path` — решить, добавлять ли на фасад (в варианте A он был в
`Storage`); предлагаю добавить рядом с `spectrum_data_dir()`.

## Тесты (headless)

`tests/test_workspace_layers.py` (16 тестов):

- `nav.exp.load` / `nav.equ.load` / `nav.sbr.load` — текстовые модели;
- `nav.frtc.load` / `nav.spectrum.load` — `Result` (`@safe`) + round-trip `save`;
- `nav.rt.load`, `nav.races.load` — конструирование по `path=`;
- `nav.load(path)` для каждого расширения (dispatch);
- `layer_for(kind)` / `layer_for_ext(ext)`;
- `RacesLayer.load_last_task/save_last_task` (Task round-trip);
- `nav.read_readme` (есть/нет), `nav.help_path`, `nav.tmp`;
- `nav.load_spectrum_data` (`gauss_spectrum` и файл);
- `nav.create('FRTCModel')` и `nav.spectrum.create()` (расширить).

`tests/test_workspace_compat.py` (13 тестов) — как в варианте A (с
`confirm=lambda _: True`, без дисплея): `.location`, `.folders`,
`folder/get_path/...`, observer + `refresh_folder`,
`FolderItemAdapter.save_model/remove`, делегирование.

Существующий `tests/test_navigator.py`: изменён **один импорт** —
`WorkspaceNavigator` теперь из `astra_box.workspace_layers` (база и её тесты
не тронуты).

## Риски

1. `WorkspaceNavigator` переезжает `navigator.py` → `layers.py`; правится импорт
   в `tests/test_navigator.py` и в будущем адаптере.
2. Неоднородность `load` (голый `Model` vs `Result` у frtc/spectrum) сохраняется
   — это ломает `RaceZip` (`is_successful`); унификация (`load_typed -> Result`)
   — фаза 4 вместе с правкой `RaceZip`.
3. Импорт `AstraBox.Models.*` из нового пакета — временная связь до фазы 5.
4. `messagebox` и observer живут в адаптере как переходные (уточнение — в
   варианте A, раздел «Риски»).
5. `RTModel`/`RaceModel` в `create` пока не создаются (`ModelFactory.create_model`
   их не умеет) — сохранить текущий набор (exp/equ/sbr/frtc/spectrum).

## Реализация (итог)

- Модуль слоёв — **`src/astra_box/workspace_layers.py`** (фасад
  `WorkspaceNavigator`, базовые `Navigator`/`LayerNavigator`/`RacesNavigator`
  остались в `navigator.py`).
- Адаптер — **`src/astra_box/workspace_compat.py`** (`WorkspaceAdapter`,
  `FolderAdapter`, `FolderItemAdapter`).
- Тесты: `tests/test_workspace_layers.py` (16), `tests/test_workspace_compat.py`
  (13); всего в наборе — 79. DoD зелёный (`compileall`, `pytest`,
  `smoke_test.py`).
- Слои получили метаданные `TITLE`/`TAG`/`SORT_DIRECTION` (нужны UI).
- `save()` слоя сам создаёт папку (`ensure()`), т.к. `frtc`/`spectrum` —
  необязательные и не создаются фасадом.

## Открытые вопросы — ЗАКРЫТЫ

1. Имя модуля — **`workspace_layers.py`** (решение юзера).
2. `spectrum_data_path(fn) -> Result` — **добавлен на фасад** (решение юзера).
3. Вопрос 5 (из родительской темы): **формат держат модели + слой**,
   центрального `Storage` нет — подтверждено юзером.
