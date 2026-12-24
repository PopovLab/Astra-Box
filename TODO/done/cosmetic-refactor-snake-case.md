# Косметический рефакторинг: snake_case и логичная структура модулей

Статус: `[x]` — выполнено (шаги 1–6; ручной GUI-прогон проверен).

## Контекст

После объединения `AstraBox/` и `core/` в один пакет `src/astra_box/` (v0.3.5)
структура унаследовала старые имена: CamelCase-модули (`Astra.py`, `Config.py`,
`Task.py`, `RaceZip.py`, `History.py`), CamelCase-файлы моделей
(`FRTCModel.py`, `SpectrumModel_v2.py`, …), CamelCase-папки и файлы в `gui/`
(`Pages/`, `Views/`, `RaceTab/`, `ToolBox/`, `Dialogs/`, `App.py`, `Window.py`,
`RunAstraPage.py`, …). Плюс `gui/` перемешана по смыслу: `Views/` содержит и
виджеты и вьюхи моделей, `ToolBox/` — и графики matplotlib и виджеты
(`ComboBox`, `ImageButton`).

Цель — чисто косметический проход: **snake_case везде** + более логичная
группировка `gui/` и `models/`. Логика не меняется.

## Прогресс (по шагам)

- [x] **Шаг 1: `workspace/` подпакет** — `navigator.py`, `layers.py` (было
  `workspace_layers.py`), `compat.py` (было `workspace_compat.py`); импорты
  `astra_box.workspace.*`; логика не менялась.
- [x] **Шаг 2: `Astra.py` → `astra.py`** — «модуль, который знает всё о программе
  ASTRA»: остаётся в корне пакета, `data_folder` + модели профилей
  (`AstraProfile`/`ProfileList`); мёртвый код (`basic_folder` и т.п.) пока
  не удаляем (решение человека). Импорты `astra.data_folder` в `RaceModel`,
  `RaceZip`, `WSLRunner`.
- [x] **Шаг 3: корневые доменные модули** — `Config.py`→`config.py`,
  `History.py`→`history.py`, `RaceZip.py`→`race_zip.py`, `Task.py`→`task.py`;
  импорты `config.*`, `race_zip.*`, `history.*`, `from astra_box.task import Task`.
- [x] **Шаг 4: `models/` → snake_case** (16 файлов: `exp_model.py`,
  `frtc_model.py`, `race_model.py`, `spectrum_model.py` (было
  `SpectrumModel_v2.py`), `timestamp_files.py` (было
  `TimestampFilesManager.py`) и т.д.); алиасы модулей — `radial_data`,
  `data_series`, `root_model`, `spectrum_model`.
- [x] **Шаг 5: `gui/`** — `app.py`, `window.py` + подпакеты `widgets/`,
  `pages/`, `views/`, `plots/`, `results/` (бывший `RaceTab`), `dialogs/`
  (все файлы snake_case); импорты переписаны по всему репо (52 файла).
  Нюанс Windows: каталоги `Pages`/`Views`/`Dialogs` и новые `pages`/`views`/
  `dialogs` — одна и та же папка (регистронезависимая ФС) — переименовано
  через временное имя, старые `__init__.py` убраны из индекса.
- [x] **Шаг 6: финальная проверка** — `compileall`, `pytest tests` (98),
  `smoke_test` — зелёные; ручной GUI-прогон — ок; тема перенесена в `done/`.

## Принципы

- Имена модулей/подпакетов — snake_case (PEP 8); правило простое:
  CamelCase → snake_case, аббревиатуры склеиваются (`FRTCPage` → `frtc_page`,
  `LHCDRadialPlot` → `lhcd_radial_plot`).
- Имена классов НЕ трогаем (`Task`, `Kernel`, `RunAstraPage`, …).
- `_v2`-суффиксы файлов:
  - `SpectrumModel_v2.py` → `spectrum_model.py` (v1 удалён, суффикс не нужен);
  - `TrajectoryPlot_v2.py` → `trajectory_plot_v2.py` (остаётся: есть оба —
    `trajectory_plot.py` старый формат и `trajectory_plot_v2.py` новый).
- Каталоги верхнего уровня: `common/`, `engine/`, `models/`, `gui/`,
  `workspace/` (новый подпакет) — snake_case/строчные.

## Предлагаемая структура

```text
src/astra_box/
├── __init__.py
├── astra.py                 ← Astra.py      (знание о программе ASTRA: data_folder, профили)
├── config.py                ← Config.py     (профили ASTRA, Run.timeout)
├── history.py               ← History.py
├── task.py                  ← Task.py       (Task, TaskList)
├── race_zip.py              ← RaceZip.py
│
├── workspace/               ← подпакет (было 3 файла в корне)
│   ├── __init__.py
│   ├── navigator.py         ← navigator.py
│   ├── layers.py            ← workspace_layers.py
│   └── compat.py            ← workspace_compat.py
│
├── common/                  fsprobe.py, shell.py, wsl_discovery.py  (как есть)
│
├── engine/                  job.py, kernel.py, astra_job.py,
│                            runners/wsl.py                          (как есть)
│
├── models/
│   ├── astra_profiles.py    ← AstraProfiles.py
│   ├── exp_model.py         ← ExpModel.py
│   ├── equ_model.py         ← EquModel.py
│   ├── sbr_model.py         ← SbrModel.py
│   ├── frtc_model.py        ← FRTCModel.py
│   ├── spectrum.py          ← Spectrum.py       (BaseSpectrum/Gauss/1D/Scatter)
│   ├── spectrum_model.py    ← SpectrumModel_v2.py
│   ├── text_model.py        ← TextModel.py
│   ├── plain_text_model.py  ← PlainTextModel.py
│   ├── root_model.py        ← RootModel.py
│   ├── race_model.py        ← RaceModel.py
│   ├── trajectory_model.py  ← TrajectoryModel.py
│   ├── data_series.py       ← DataSeries.py
│   ├── radial_data.py       ← RadialData.py
│   ├── zip_reader.py        ← ZipReader.py
│   └── timestamp_files.py   ← TimestampFilesManager.py
│
└── gui/
    ├── app.py               ← App.py
    ├── window.py            ← Window.py
    ├── widgets/             ← общие виджеты:
    │                          ui_element.py (UIElement.py), widgets.py (Widgets.py),
    │                          combo_box.py (ToolBox/ComboBox.py),
    │                          image_button.py (ToolBox/ImageButton.py),
    │                          slider.py (Views/tkSliderWidget.py),
    │                          content_frame.py, header_panel.py, rack_frame.py,
    │                          list_view.py, table_view.py, tree_selection.py,
    │                          sheet_view.py, log_console.py  (из Views/)
    ├── pages/               ← Pages/*: run_astra_page.py, race_page.py,
    │                          frtc_page.py, exp_page.py, spectrum_page.py,
    │                          task_page.py, text_page.py, read_me_page.py,
    │                          empty_page.py, info_panel.py
    ├── views/               ← Views/* — панели/вьюхи над моделями:
    │                          frtc_view.py, spectrum_view.py, extra_race_view.py,
    │                          scalar_vars_view.py, summary_view.py,
    │                          task_list_view.py, text_view.py
    ├── plots/               ← ToolBox/*Plot.py + VerticalNavigationToolbar.py:
    │                          maxwell_plot.py, spectrum_plot.py,
    │                          trajectory_plot.py, trajectory_plot_v2.py,
    │                          distribution_plot.py, driven_current_plot.py,
    │                          exec_time_plot.py, radial_data_plot.py,
    │                          radial_dc_plot.py, series_plot.py,
    │                          time_series_plot.py, vertical_toolbar.py
    ├── results/             ← RaceTab/* (вкладки результатов расчёта):
    │                          race_view.py, equilibrium_tab_view.py,
    │                          diffusion_tab_view.py, f_derivative_tab_view.py,
    │                          maxwell_tab_view.py, spectrum_tab_view.py,
    │                          lhcd_radial_tab_view.py, lhcd_radial_plot.py,
    │                          trajectory_tab_view.py, tab_view_basic.py
    └── dialogs/             ← Dialogs/*: plot_setting_dialog.py, setting.py
```

Почему так разделено `gui/` (по разбору классов и импортов):

- **widgets** — переиспользуемые элементы без привязки к модели
  (`UIElement`-поля, `Widgets`, `ContentFrame`, `HeaderPanel`, `RackFrame`,
  `ListView`, `TableView`, `LogConsole`, `tkSliderWidget`, `ComboBox`,
  `ImageButton`, `TreeSelection`, `SheetView`);
- **views** — панели/вьюхи над моделью или данными (`FRTCView`,
  `SpectrumView`, `ExtraRaceView`, `ScalarVarsView`, `SummaryView`,
  `TaskListView`, `TextView`);
- **plots** — всё с matplotlib (`*Plot.py`, `SpectrumPlot`, `TrajectoryPlot*`,
  `VerticalNavigationToolbar`);
- **results** — вкладки просмотра результата расчёта (бывший `RaceTab`);
- **pages** — страницы рабочей зоны (как были, snake_case);
- **dialogs** — диалоги (`PlotSettingDialog`, `Setting`).

## Механика

1. `git mv` файлов/каталогов (история файлов сохраняется; пустые
   `__init__.py` в подпакетах создаются/переезжают).
2. Скрипт-замена импортов по всем `*.py` (как при переносе `AstraBox/` →
   `astra_box/`): `from astra_box.gui.Pages.RunAstraPage import …` →
   `from astra_box.gui.pages.run_astra_page import …` и т.п.;
   правила по префиксам подпакетов (`Pages`, `Views`, `RaceTab`,
   `ToolBox`, `Dialogs`, `Models` → новые имена).
3. Обновить: `main.py`, `tools/run_task.py`, `tools/smoke_test.py`, `tests/*`,
   `AGENTS.md` (карта кода, примеры путей/импортов), активные TODO-темы.
   `TODO/done/` и `CHANGELOG.md` (история) не трогать.
4. Проверка: `compileall -q src tools main.py`; `pytest tests`; `smoke_test.py`;
   ручной GUI-прогон (`main.py` → Run ASTRA); `tools/run_task.py --help`.

## DoD

- Нет `.py`-файлов и каталогов пакета с CamelCase-именами (кроме
  «вынужденных»: `Engine`/`Astra` словарём в имени файла не считаются).
- `pytest tests` — зелёные, `smoke_test.py` — `ALL OK`.
- GUI-прогон и `tools/run_task.py` работают как раньше.
- Классы и логика не менялись; `git log` показывает переименования (`git mv`).

## Вопросы (решить перед стартом)

1. **Глубина**: полный вариант (разделение `gui/` на
   `widgets/views/plots/results`) или только snake_case в существующих
   каталогах (`Pages/` → `pages/`, `Views/` → `views/`, без перекладывания
   файлов)? Рекомендуется полный — один проход вместо двух.
2. **`workspace/` подпакет** (navigator/layers/compat) — делать? Или оставить
   три файла в корне пакета?
3. **Топ-модули** (`astra.py`, `config.py`, `history.py`, `task.py`,
   `race_zip.py`) — решено: оставить в корне пакета; `astra.py` — «знание о
   программе ASTRA» (не только папки).
4. **Имена**: `results/` (бывший `RaceTab`) и `plots/` (бывший `ToolBox`) —
   ок? Или `race_tabs/` / `toolbox/`?
5. **`SpectrumModel_v2.py` → `spectrum_model.py`** — согласен?
