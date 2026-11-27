# Рефакторинг: пакет `src/astra_box` и замена `WorkSpace` на `Navigator`

Статус: `[~]`.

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
  ветке `dev`.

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
│   ├── wsl.py         # as-is: обнаружение дистрибутивов → UNC-корни
│   └── settings.py    # адаптировать (или оставить History/Config — см. вопрос 4)
├── navigator.py       # Navigator(base) + LayerNavigator + AstraNavigator(фасад)
├── storage.py         # IO моделей: save/load/spectrum (заменяет IO в WorkSpace)
└── app.py             # новый App (шов входа)
```

Маппинг домена AstraBox на `Navigator`:

- `AstraNavigator(root=workspace)` — фасад, как `DataNavigator`. Слои:
  `.exp`, `.equ`, `.sbr`, `.rt`, `.frtc`, `.spectrum`, `.races`
  (+ `.tmp`, `.spectrum_data`, `.doc`).
- exp/equ/sbr/rt/frtc/spectrum — обобщённый `LayerNavigator(SUBDIR, EXT)`;
  `races` — свой подкласс (`last_task`, `task.json`).
- `Navigator` **не знает** про `ExpModel`/`FRTCModel` — только пути.
  IO уходит в `storage.py`.

Маппинг API:

| Сейчас | Станет |
|---|---|
| `WorkSpace(loc)`, `.location` | `AstraNavigator(root)`, `.root` |
| `.folder()`, `.folders`, `.folder_content()` | `.exp`, `.equ`, … + `layer.items()` |
| `.get_path(type, sub)` | `layer.dir()` / `layer.path(sub)` |
| `.save_model` / `.load_model` | `storage.save(model)` / `storage.load(path)` |
| `.refresh_folder` | удаляется → GUI зовёт `populate()` |
| `.get_last_task/save_last_task` | `races`-навигатор или `storage` |
| `.get_help_path/get_ReadMe` | `AstraNavigator.help_path()/readme()` |
| `.load_spectrum_data` | `storage.load_spectrum(...)` |
| `Folder.attach/raise_event` | удаляется → `populate()` |
| `FolderItem` | обычный `Path` (вью строит GUI) |

## Фазы (согласованы)

0. Завести `pytest` + тесты на текущий `WorkSpace` (зафиксировать поведение).
1. Портировать `common/` (`fsprobe`, `shell`, `wsl` — как есть; `settings` —
   решить) в `src/astra_box/`. Нулевой риск, ничего не подключено.
2. Реализовать `navigator.py` (`Navigator`/`LayerNavigator`/`AstraNavigator`) —
   чистый, полностью тестируемый headless код, рядом со старым.
3. `storage.py` (IO моделей) + **адаптер** совместимости со старым
   `WorkSpace` поверх `AstraNavigator`.
4. Переключать потребителей по одному: `App` → `Window` → `Pages` → `Views`
   (здесь умирает observer).
5. Удалить старые `WorkSpace`/`App`, оформить packaging и запись в `AGENTS.md`.

Фазы 1–3 безопасны и проверяются `compileall` + `smoke_test` + `pytest`.
Фазы 4–5 — только на живом GUI (нужен дисплей), высокий риск.

## Задачи

- [x] Фаза 0: `pytest` + тесты поведения `WorkSpace` (`tests/test_workspace.py`,
      22 теста). Добавлена dev-зависимость `pytest`, шаг pytest в DoD `AGENTS.md`.
- [ ] Фаза 1: порт `common/` (`fsprobe`, `shell`, `wsl`) в `src/astra_box/`.
- [ ] Фаза 2: `navigator.py` + headless-тесты.
- [ ] Фаза 3: `storage.py` + адаптер `WorkSpace`-совместимости.
- [ ] Фаза 4: миграция потребителей (`App` → `Window` → `Pages` → `Views`).
- [ ] Фаза 5: удаление старых `WorkSpace`/`App`, packaging, `AGENTS.md`.

## Замечание про editable-установку

Уточнение к анализу: проект **уже** ставится editable. `uv sync`/`uv add`
собирают wheel и кладут `.pth` (`_editable_impl_astrabox.pth`), добавляющий
корень репозитория в `sys.path`; дистрибутив называется `astrabox`, а
импортируется по-прежнему `AstraBox`. Это важно для фазы 5: при переезде в
`src/` hatchling должен указывать пакеты `src/AstraBox` и `src/core`
(`[tool.hatch.build.targets.wheel] packages = [...]`), а `.pth` будет
указывать на `src/`.

## Риски / болячки

1. **Observer → populate.** `ListView`/`TableView` сидят на `Folder.attach` +
   `raise_event('itemsRefresh'/'itemsRemoved')`. У `Navigator` событий нет —
   вью придётся переписать на перестройку (как `W2DNavigatorApp.populate`).
   Основной объём UI-работы, headless не проверяется.
2. **`FolderItem` как контракт.** `Pages` дергают
   `folder_item.path/.remove()/.on_update/.model_kind/.comment/.save_model()`.
   Навигатор вернёт `Path` — либо тонкая вью-модель, либо правки всех `Pages`.
3. **`comment` из zip** (в `races`) в `Path` не влезает — нужна обёртка.
4. **Совместимость со старым UI.** Чтобы старый `Window` заработал поверх
   `AstraNavigator`, нужен адаптер (duck-typed под старый `WorkSpace`) — это и
   позволяет мигрировать по одному потребителю.
5. **`messagebox` в модели** уходит в UI — перенос кода заметен, но правилен.

## Открытые вопросы

1. Фазы 0–5 — согласованы (да). Остальное ниже — на согласовании.
2. **События:** убираем observer и переходим на `populate()` (как Wave2D), или
   пока оставляем тонкую шину событий, чтобы не трогать `ListView`/`TableView`?
3. **Корни:** один workspace с подпапками (рекомендуется) или как в Wave2D —
   отдельный настраиваемый корень на каждый слой?
4. **Настройки:** берём `settings.py` из Wave2D или оставляем наши
   `History.py`/`Config.py`?
5. **IO моделей:** отдельный `storage.py` (рекомендуется) или методы на самих
   моделях?
6. **`FolderItem.comment`:** оставляем вью-модель или отказываемся от
   комментария?

## Связь

- Внешний образец: `D:\Code\Wave2D\wave2d-visualizer\src\common`
  (`navigator.py`, `settings.py`, `fsprobe.py`, `shell.py`, `wsl.py`).
- `AGENTS.md` — карта кода, конвенции, «Активная vs устаревшая реализация».
- `legacy-duplicate-modules.md` — похожая тема «мёртвых дублей».
- `model-factory-workspace-api.md`, `spectrum-v1-location-path.md` — часть
  проблем снимется новым API `Navigator`/`storage`.
