# Дубли классов (косметика/чистка): устранить по очереди

Статус: `[x]` — все 6 пунктов сделаны (по одному коммиту).
Источник: [`../repo-quality-review.md`](../repo-quality-review.md), раздел «Наследие
GUI/models: дубли и крупные файлы».

## Правило

Один пункт = один коммит (или пара: код + заметка), после каждого — DoD
(`compileall`, `smoke_test.py`, `pytest`, `ruff check`) и отметка здесь.
Порядок — от простого к сложному (сначала чистое удаление дубля, потом
решения про API/поведение).

## Список (по порядку)

### 1. `VerticalNavigationToolbar2Tk` — `[x]` (сделано)

- Дубль: `gui/plots/vertical_toolbar.py:5` и `gui/plots/spectrum_plot.py:16`
  (21 строка скопирована дословно: `pack_propagate(True)`, вертикальные
  `_Button`/`_Spacer`, пустой `set_message`).
- Живой: `vertical_toolbar.py` (импортируют 12 модулей: `distribution_plot`,
  `driven_current_plot`, `exec_time_plot`, `maxwell_plot`, `radial_data_plot`,
  `radial_dc_plot`, `series_plot`, `time_series_plot`, `trajectory_plot`,
  `trajectory_plot_v2`, `equilibrium_tab_view`, `lhcd_radial_plot`,
  `scalar_vars_view`).
- План: в `spectrum_plot.py` удалить локальный класс и импортировать из
  `vertical_toolbar.py`. Правок поведения нет.
- Сделано: копия из `spectrum_plot.py` удалена, импорт из
  `vertical_toolbar.py`; `ruff`/`compileall`/`smoke_test`/`pytest` (107) — ok.

### 2. `TabViewBasic` — `[x]` (сделано)

- Дубль: `gui/results/tab_view_basic.py:7` и `gui/views/scalar_vars_view.py:10`
  (идентичный код; отличие только в аннотации `model: RaceModel` vs `model`).
- Живой: `results/tab_view_basic.py` (наследуют ~10 вкладок результатов);
  копия в `scalar_vars_view.py` нужна только для `ScrollableFrame`/`ScalarVarsView`.
- План: в `scalar_vars_view.py` удалить локальный класс, импортировать
  `TabViewBasic` из `gui/results/tab_view_basic.py`. Проверить, что
  `ScrollableFrame(container, *args, **kwargs)` передаёт `model` и не ломается
  на аннотации (аннотация рантайм не проверяет).
- Решение (вариант Б): общий класс живёт в `gui/widgets/tab_view_basic.py`
  (переиспользуемый виджет, без импорта `RaceModel` — аннотация ослаблена).
  `results/*` и `views/scalar_vars_view.py` импортируют оттуда; локальная копия
  в `scalar_vars_view.py` удалена. `ruff`/`compileall`/`smoke_test`/`pytest` (107) — ok.

### 3. `InfoPanel` — `[x]` (сделано)

- Дубль: `gui/pages/info_panel.py:6` (`InfoPanel(master, model)`, берёт
  `model.task.*`) и `gui/pages/task_page.py:9` (`InfoPanel(master, task)`,
  берёт `task.*`). Виджет одинаковый.
- Потребители: `race_page.py:120` → `InfoPanel(self, self.model.task)`;
  `task_page.py` → `InfoPanel(self, self.model.sel_task)`.
- План: оставить один `InfoPanel(master, task)` в `info_panel.py`
  (`model.task` → `task`), в `task_page.py` удалить класс и импортировать из
  `info_panel.py`, в `race_page.py` передавать `self.model.task`.
- Риск: `RaceModel.task` заполняется в `load()` (`self.task =
  Task.load_from_file(...)`) — проверить, что в `race_page` к этому моменту
  он есть (как `InfoPanel` уже делал `model.task`).
- Сделано: один `InfoPanel(master, task)` в `pages/info_panel.py`; копия из
  `pages/task_page.py` удалена (импортирует из `info_panel.py`);
  `race_page.py:120` передаёт `self.model.task`. `RaceModel.load()` заполняет
  `self.task`, так что поведение сохранено. Проверки — ok.

### 4. `ComboBox` — `[x]` (сделано)

- Дубль: `gui/widgets/combo_box.py:4` — рабочий виджет (label + combobox,
  API `(master, title, values, width)`), используется в `run_astra_page.py`.
- `gui/widgets/widgets.py:27` — **пустая заглушка** (`__init__: pass`,
  API `(master, item)`), нужна только для `create_widget(frame, item)` в том же
  файле; `create_widget` в репо **никем не вызывается** (проверено grep-ом).
- План: выяснить, живой ли вообще `widgets.py`; проверено grep-ом — **весь модуль мёртв**: `create_widget` никем не вызывается, а классы `Checkbox`/`TextBox`/`StringBox`/`ListBox`/`IntTextBox`/`FloatTextBox` не импортируются нигде (есть только закомментированное упоминание в `ui_element.py:11`).
  - если мёртв — удалить `widgets.py` целиком отдельным коммитом;
  - если нужен — удалить дубль-заглушку, а `create_widget` привязать к
    рабочему `combo_box.ComboBox` (потребует адаптер `item → title/values`).
- Сделано: `widgets.py` удалён целиком (115 строк, вкл. заглушку `ComboBox`),
  из `ui_element.py` убран мёртвый комментарий `#return StringBox(...)`.
  `ruff`/`compileall`/`smoke_test`/`pytest` (107) — ok.

### 5. `Navigator` (коллизия имён, matplotlib-тулбары) — `[x]` (сделано)

- `workspace/navigator.py:41` — доменный `Navigator` (пути/ФС), оставить как есть.
- Дубли-тёзки в GUI:
  - `gui/plots/spectrum_plot.py:73` — `Navigator(VerticalNavigationToolbar2Tk)`
    с `on_cross` и `mouse_move`;
  - `gui/views/extra_race_view.py:86` — `Navigator(NavigationToolbar2Tk)` с тем
    же `on_cross`/`mouse_move` (логика `mouse_move` идентична, отличие —
    базовый класс: вертикальный тулбар vs стандартный).
- План: вынести один класс (напр. `CrosshairToolbar`/`PlotNavigator`) в
  `gui/plots/vertical_toolbar.py` (после п. 1), использовать в обоих местах;
  локальные `Navigator` удалить. Проверить, где ещё используется
  `on_cross` (`spectrum_plot.py`), и сохранить поведение.
- Риск: `extra_race_view` использует горизонтальный `NavigationToolbar2Tk`,
  а `spectrum_plot` — вертикальный; параметризовать базовый класс или сделать
  миксин с `mouse_move`.
- Сделано (вариант В):
  - `gui/plots/vertical_toolbar.py` — добавлен `CrosshairToolbar`
    (вертикальный, `on_cross` + `mouse_move`);
  - `gui/plots/spectrum_plot.py` — локальный `Navigator` удалён, используется
    `CrosshairToolbar` (поведение `SpectrumChart.on_cross` то же);
  - `gui/views/extra_race_view.py` — локальный `Navigator` удалён (он был
    бесполезен: `on_cross` нигде не назначался), `ZimPlot` использует обычный
    `NavigationToolbar2Tk`; отладочный `print(s)` в `mouse_move` убран;
  - `class Navigator` в GUI больше нет (остался только доменный
    `workspace/navigator.py`). Проверки — ok.

### 6. `TrajectoryPlotOptionWindows` — `[x]` (сделано)

- `gui/plots/trajectory_plot.py:11` (старый формат) и
  `gui/plots/trajectory_plot_v2.py:26` (новый формат) — окна настроек с
  разным набором опций: v2 добавляет `CheckButtun`, чекбоксы `show_grid`,
  `show_axis_labels`, `show_trajectory`, `show_power_density*`, `Slider` и др.
- Это осознанная пара v1/v2 (как `trajectory_plot.py` и
  `trajectory_plot_v2.py`), слепое слияние сломает один из форматов.
- Варианты (решить при подходе):
  - (а) оставить как есть, только переименовать/вынести общие куски
    (`combo1/combo2`, `cut_index` Scale) в общий хелпер;
  - (б) один класс с флагами возможностей (v1/v2);
  - (в) удалить v1-путь, если старый формат траекторий больше не нужен
    (отдельный вопрос к человеку).
- Сделано (вариант а): общий класс в новом модуле
  `gui/plots/trajectory_plot_options.py` (`CheckButtun` +
  `TrajectoryPlotOptionWindows(master, plot_options, checkboxes, ...)`);
  v1/v2 передают свой список чекбоксов (`CHECKBOXES`), дубли классов
  удалены, отладочные `print` в обработчиках убраны. Проверки — ok.
  Решение человека: v1-путь (`trajectory_plot.py`) пока оставляем — оба
  формата живые (`trajectory_tab_view` выбирает по версии модели).

## Проверено при создании заметки

- Все 6 пар дублей на месте (grep `class …` по `src`).
- `create_widget` из `widgets.py` не вызывается ни в `src`, ни в `tools`,
  ни в `tests`.
- `Rollout`: `pytest tests` — 107 passed (базовая линия до правок).

## Связь

- [`../repo-quality-review.md`](../repo-quality-review.md) — приоритет 4.
- [`cosmetic-refactor-snake-case.md`](cosmetic-refactor-snake-case.md) —
  откуда взялись дубли (перенос без чистки).
