# Быстродействие `TrajectoryPlot_v2` (много лучей)

Статус: `[~]` — основные оптимизации отрисовки и UX загрузки сделаны
(`cc2889a`, `ea48ab5`, `24530bc`, `3acdbc0`); остались медленное чтение
момента из zip и часть путей отрисовки.

## Контекст

При большом числе лучей график траекторий v2 тормозил: перерисовка занимала
~1.5 с и запускалась на каждое движение слайдера Theta/Spectrum, окно
«замирало». Дополнительно при переключении момента времени чтение/парсинг
лучей из zip занимает ~2 с без индикации.

## Замеры (до/после)

Условия: архив `D:\PopovLab\FRTC_v7\races\2026_04_09_23_09_06.zip`,
папка `TRAJ_NEG` (v2): 1071 серия, 693 валидных луча (`mbad==0`), 32985 точек,
30638 точек `driver==2` (driver==4 — 0). `numpy 2.5.5`, `matplotlib` Agg,
`figsize=(6,6), dpi=100`, `show_marker=True`. Замер headless:
`object.__new__(TrajectoryPlot_v2)` + Agg-оси (методы отрисовки не требуют Tk).

| Этап | До | После |
|---|---|---|
| `TrajectoryModel.select_series(0)` (чтение/парсинг zip, cache miss) | 2.11 s | 2.11 s (не менялось) |
| построение сегментов: цикл по лучам (pandas) | 0.415 s | — |
| построение маркеров (2 `RegularPolyCollection` на луч) | 0.769 s | — |
| **итого построение** | **1.184 s** | **0.043 s** warm / 0.224 s cold (кэш ~0.18 s один раз на момент) |
| `LineCollection` | 0.006 s | (входит в построение) |
| `canvas.draw()` (рендер) | 0.279 s | 0.272 s |
| **полный redraw** | **~1.47 s** | **~0.32 s** (~4.6×) |
| коллекций на осях | 1387 (1 + 2×693) | 2 (1 линия + 1 маркеры) |

Построение (без рендера) ускорилось ~27× (1.184 → 0.043 s warm).
`select_series` остался ~2.1 s — при переключении момента показывается
надпись «Загрузка данных…» (`ea48ab5`, `24530bc`), промежуточные индексы при
быстром движении слайдера схлопываются в последний.

GUI-проверка выполнена человеком: маркеры/цвета/линии корректны,
загрузка показывается на каждом чтении, слайдеры плавные.

## Что сделано

- **`af0402a`** (подготовка, не производительность): чистка
  `TrajectoryPlot_v2` — единый `divider(ray, x_axis, y_axis)` вместо
  `divider`/`divider2`, общий `_draw_ray_collection`, объединение
  `draw_power_density*` в `_draw_power_density(axis, color_seg_fn)`,
  упрощение `init_axis`/`update_plot_options` (`PLOT_FLAGS`), убраны
  отладочные `print`, исправлен баг двойного `segs.append(curve)` в
  `draw_graphics` (линии рисовались дважды, цвета не совпадали).
- **`cc2889a`** (производительность):
  - батчинг маркеров: одна `RegularPolyCollection` на driver==2 и одна на
    driver==4 на весь график вместо 2 коллекций на каждый луч
    (`_add_marker_collection`, `_driver_points`);
  - кэш numpy-массивов лучей (`_build_series_cache`, `_series_cache`/
    `_cache_source`): при смене момента (`traj_model.traj_series` —
    новый объект после `select_series`) колонки DataFrame один раз
    переводятся в numpy (`__index__`, `__driver2__`, `__driver4__`);
    redraw слайдеров/чекбоксов больше не гоняет `pandas.iloc`/булевы
    маски по всем лучам; `get_good_traj()` фильтрует по кэшу;
  - `divider`/`create_markers` заменены на `_column_slice`/`_driver_points`/
    `_add_marker_collection`.
- **`ea48ab5` + `24530bc`** (UX чтения ~2 c):
  - `TrajectoryPlot_v2.loading_label` + `show_loading()`/`hide_loading()` —
    плашка «Загрузка данных…» по центру графика (`place(relx=0.5, rely=0.5)`,
    `lift`);
  - `TrajectoryView_v2.select_moment()` показывает её на время
    `traj_model.select_series(index)` + `plot.update()`;
  - `TrajectoryTab.init_ui()` показывает такую же надпись на время первичной
    загрузки `TrajectoryModel(...)` (работает и для v1);
  - `show_loading()` вызывает `self.tk.call('update')` (не `self.update()` —
    в `TrajectoryPlot_v2` этот метод переопределён как перерисовка графика),
    иначе Windows не перерисовывал окно до блокирующего чтения;
  - guard `_selecting`/`_pending_index` в `TrajectoryView_v2.select_moment`:
    вложенные вызовы при `update` не запускают чтение параллельно, а
    откладывают последний индекс (промежуточные схлопываются).
- **`3acdbc0`** (слайдеры): `update_theta`/`update_spectrum_index` →
  `_schedule_update()`: отложенная перерисовка через `after(60 ms)` с
  `after_cancel` предыдущего таймера; `destroy()` отменяет таймер. Виджет
  `gui/widgets/slider.py` не менялся (debounce в колбэках v2).

## Что осталось

- **`TrajectoryModel.select_series` ~2.1 s** на cache-miss (чтение/парсинг
  1071 серии через `pandas.read_csv` в `RaceModel.read_trajectory_series`).
  Варианты: оптимизировать парсинг (меньше DataFrame-объектов/векторизация),
  фоновая предзагрузка соседних моментов, либо вынести чтение в поток с
  применением результата в главном потоке Tk.
- **Тяжёлые режимы `power_density`/`power_density2`** всё ещё идут через
  pandas (`make_color_seg*` от `series['traj'].iloc[:cut_index]`) — если
  тормозят на больших данных, перевести на тот же numpy-кэш.
- **v1 (`TrajectoryPlot`) не трогали** — у него похожие циклы по лучам;
  при необходимости применить батчинг/кэш.
- Подобрать задержку debounce (сейчас 60 ms) по ощущениям.
- Опционально: headless-бенчмарк/регрессионный тест (подход из замеров:
  `object.__new__(TrajectoryPlot_v2)` + Agg) или вынос чистых хелперов в
  тестируемые функции.

## Как воспроизвести замер

1. Загрузить архив: `RaceModel.load(path)`, `TrajectoryModel(rm, 'TRAJ_NEG')`,
   `tm.select_series(0)` — замерить время.
2. Создать объект без Tk: `p = object.__new__(TrajectoryPlot_v2)`; заполнить
   `p.traj_model = tm`, `p.plot_options = default_plot_options()` (+
   `term_list`/`max_index`/`cut_index`, `show_marker=True`),
   `min_theta/max_theta/min_spectrum_index/max_spectrum_index` из `tm`,
   `p.colormaps = matplotlib.colormaps['nipy_spectral']`,
   `p._series_cache = []`, `p._cache_source = None`.
3. На Agg-осях: `p._draw_ray_collection(ax, 'R', 'Z')` (cold/warm — с
   `ax.clear()`), затем `fig.canvas.draw()`; сравнить число коллекций на
   осях и их offsets.

## Связь

- [`done/duplicate-classes.md`](done/duplicate-classes.md) — п. 6
  (`TrajectoryPlotOptionWindows`, тот же файл).
- [`repo-quality-review.md`](repo-quality-review.md) — крупные файлы /
  разбиение `trajectory_plot_v2.py`.
- Коммиты: `af0402a`, `cc2889a`, `ea48ab5`, `24530bc`, `3acdbc0`.
