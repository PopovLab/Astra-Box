# Фаза 2: дизайн `navigator.py` (`Navigator` / `LayerNavigator` / `WorkspaceNavigator`)

Статус: `[x]` — реализовано (`src/astra_box/navigator.py` +
`tests/test_navigator.py`). Родительская тема —
[`src-astra-box-navigator.md`](src-astra-box-navigator.md).

## Цель фазы

Реализовать `src/astra_box/navigator.py` — **чистый, полностью headless**
слой навигации по workspace. Рядом со старым `AstraBox/WorkSpace.py`, ни к
чему не подключён. Только пути и файловая система: ни моделей, ни IO, ни
событий, ни UI.

**Не входит (следующие фазы):**
- IO моделей — `storage.py` (фаза 3);
- адаптер совместимости со старым `WorkSpace` (фаза 3);
- уведомление UI / `populate()` (фаза 4, см. вопрос 2 родительской темы);
- `app.py`, packaging (фаза 5).

## Раскладка workspace (из `default_catalog`)

Один workspace с подпапками (решение 3). Слои:

| Слой (атрибут) | Папка (`SUBDIR`) | Расширения (`EXT`) | required | Сортировка |
|---|---|---|---|---|
| `.exp` | `exp` | `.exp` | да | по имени |
| `.equ` | `equ` | `.equ` | да | по имени |
| `.sbr` | `sbr` | `.f`, `.f90` | да | по имени |
| `.rt` | `ray_tracing` | `.rt` | нет | по имени |
| `.frtc` | `frtc` | `.frtc` | нет | по имени |
| `.spectrum` | `spectrum` | `.spm` | нет | по имени |
| `.races` | `races` | `.zip` (+ файл `last_task`) | да | reverse (view) |

Служебные папки (не слои-каталоги): `tmp`, `spectrum_data`, `doc`.

## API

### `Navigator` — база

```python
class Navigator:
    """Собственная папка слоя + склейка путей. Stateless."""

    def __init__(self, root: str | Path) -> None:
        self.root = Path(root).expanduser()

    def path(self, *parts: str) -> Path:
        """Путь относительно папки слоя."""
        return self.root.joinpath(*parts)
```

Отличие от Wave2D: **root обязателен**. Никаких `settings.get_navigator_root`
и `data_root()`/env — корень workspace выбирает пользователь, app читает его из
`History`/`Config` и передаёт сюда (решение 4). Навигатор остаётся без
зависимостей и легко тестируется.

### `LayerNavigator` — обобщённый слой-папка

```python
class LayerNavigator(Navigator):
    NAME: str = ""                      # человекочитаемое имя (опц.)
    REQUIRED: bool = False
    EXT: tuple[str, ...] = ()           # допустимые расширения; () — любые

    def exists(self) -> bool: ...       # self.root.is_dir()
    def ensure(self) -> Path: ...       # mkdir(parents=True, exist_ok=True)

    def items(self, reverse: bool = False) -> list[Path]:
        """Файлы слоя с допустимыми расширениями, сортировка по имени.

        ``reverse=True`` — обратный порядок (для слоя ``races``).
        """

    def names(self, reverse: bool = False) -> list[str]: ...   # [p.name for p in items()]
    def find(self, name: str) -> Path | None: ...   # items() по имени
```

Детали:
- дискавер через `os.scandir` (без лишнего `stat`), `.gitignore` не
  показывается (отсекается по расширению, как и раньше);
- **кэша нет**: каждый вызов `items()` перечитывает ФС. Для десятков файлов
  это дёшево; `Folder._content` больше не нужен;
- `items()` возвращает `Path` (бывший `FolderItem` → обычный `Path`);
  расширение → слой сопоставляет фасад.

### `RacesNavigator(LayerNavigator)` — слой `races`

```python
class RacesNavigator(LayerNavigator):
    EXT = (".zip",)
    REQUIRED = True

    def last_task_path(self) -> Path:
        """Файл последнего задания: <races>/last_task."""
        return self.path("last_task")
```

`comment` из zip и `task.json` — **не здесь**: комментарий уходит во
вью-модель/GUI, разбор `task.json` — в `storage` (фаза 3). Навигатор отдаёт
только пути (см. вопрос 3/6 родительской темы).

### `WorkspaceNavigator` — фасад

```python
class WorkspaceNavigator:
    """Одна точка входа ко всем слоям workspace."""

    def __init__(self, root: str | Path) -> None:
        self.root = Path(root).expanduser()
        self.exp      = LayerNavigator(self.root / "exp",         ext=(".exp",))
        self.equ      = LayerNavigator(self.root / "equ",         ext=(".equ",))
        self.sbr      = LayerNavigator(self.root / "sbr",         ext=(".f", ".f90"))
        self.rt       = LayerNavigator(self.root / "ray_tracing", ext=(".rt",))
        self.frtc     = LayerNavigator(self.root / "frtc",        ext=(".frtc",))
        self.spectrum = LayerNavigator(self.root / "spectrum",    ext=(".spm",))
        self.races    = RacesNavigator(self.root / "races")

    def layers(self) -> list[LayerNavigator]: ...   # все слои в порядке каталога
    def ensure(self) -> "WorkspaceNavigator": ...   # mkdir только REQUIRED-слоёв
    def is_workspace(self) -> bool: ...             # root существует и является каталогом

    # служебные пути
    def tmp(self, name: str) -> Path:               # <root>/tmp/<name>
    def spectrum_data_dir(self) -> Path:            # <root>/spectrum_data
    def doc_dir(self) -> Path:                      # <root>/doc
    def help_path(self) -> Path:                    # <root>/doc/html/publish/index.html
    def readme_path(self) -> Path:                  # <root>/README.md
```

Конструктор слоёв — соглашение; `REQUIRED`/`NAME`/`EXT` задаются классом или
аргументом `ext=` у `LayerNavigator`. Это позволяет описывать слои данными
(как `default_catalog`), не плодя подклассы на каждый слой.

## Маппинг старый → новый

| `WorkSpace` (сейчас) | `WorkspaceNavigator` (фаза 2) |
|---|---|
| `WorkSpace(loc)`, `.location` | `WorkspaceNavigator(root)`, `.root` |
| `.folder(type)`, `.folders` | `.exp`/`.equ`/… , `.layers()` |
| `.folder_content(type)` | `layer.items()` / `layer.names()` |
| `.get_folder_content_list(type)` | `layer.names()` |
| `.get_path(type, sub)` | `layer.path(sub)` (без аргументов — папка слоя) |
| `.refresh_folder(type)` | удаляется → GUI зовёт `populate()` |
| `.get_last_task/save_last_task` | `races.last_task_path()` + `storage` |
| `.get_help_path()` | `.help_path()` |
| `.get_ReadMe()` | `.readme_path()` → чтение в app/storage |
| `.temp_folder_location(x)` | `.tmp(x)` |
| `.get_spectrum_dat_file_path(fn)` | частично `.spectrum_data_dir()` (резолв — storage) |
| `Folder.attach/raise_event` | удаляется (фаза 4) |
| `FolderItem` | `Path` |

## Отличия от Wave2D (`src/common/navigator.py`)

- **нет** `settings.get_navigator_root`/`data_root()`/env — корень задаёт app
  (решение 4);
- **нет** отдельного корня на слой — все слои подпапки одного workspace
  (решение 3);
- **нет** HDF5-специфики (`results.h5`/`report.h5`/`run_artifacts`);
- вместо `Wave2DNavigator` — набор `LayerNavigator` + `RacesNavigator`;
- сохранена идея: база `Navigator` + фасад + отсутствие кэша + `scandir`.

## Тесты (`tests/test_navigator.py`, headless)

- `LayerNavigator.items()`: фильтр по расширению (`.f`+`.f90` для `sbr`),
  сортировка по имени (и `reverse=True`), отсутствие вложенных папок,
  пустой/отсутствующий каталог → `[]`, `exists() == False`;
- `ensure()` создаёт каталог; `WorkspaceNavigator.ensure()` — только `REQUIRED`;
- `RacesNavigator`: `EXT == (".zip",)`, `last_task_path()`;
- `WorkspaceNavigator`: правильные подпапки для каждого слоя, `layers()`,
  `help_path()`/`readme_path()`/`tmp()`/`spectrum_data_dir()`;
- `.gitignore` и файлы с неразрешёнными расширениями не попадают в `items()`.

## Решённые вопросы

1. **Имена методов:** только `path()`; без аргументов — папка слоя. Свойство
   `dir` убрано.
2. **Reverse-сортировка:** `items(reverse=False)`; навигатор сортирует,
   потребитель (GUI) передаёт `reverse=True` для `races`.
3. **`items()` возвращает `Path`** (имя = `p.name`). Вью-модель с `comment` —
   уровень GUI/storage, не навигатора.
4. **Служебные `tmp`/`spectrum_data`/`doc`** — методы фасада
   `WorkspaceNavigator`.
5. **Имя фасада:** `WorkspaceNavigator`.

## Открытые вопросы

Нет — все решены. Реализация: `src/astra_box/navigator.py`,
тесты — `tests/test_navigator.py` (16 тестов).
