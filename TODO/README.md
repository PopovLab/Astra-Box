# TODO — баги и техдолг Astra-Box

Каталог с планом работ. Один файл = одна тема: контекст, задачи, открытые
вопросы. Этот `README.md` — точка входа и индекс со статусами. Выполненные
темы переносятся в `done/` (файл сохраняется как история решений).

Темы вынесены из раздела «Известные баги и техдолг» в `AGENTS.md`.

## Статусы

`[ ]` — не начато, `[~]` — в работе, `[x]` — готово.

## Индекс

### Активные

| Файл | Тема | Статус |
|---|---|---|
| [`core-kernel-refactor.md`](core-kernel-refactor.md) | `engine/`: разделить lifecycle и оркестрацию (вариант C) | `[~]` |
| [`astra-no-display.md`](astra-no-display.md) | Режим ASTRA без X-дисплея (headless-графика) | `[ ]` |
| [`agent-integration.md`](agent-integration.md) | Агент в Astra-Box: работа с workspace FRTC_v8 (шаг 1 — агент-пригодность) | `[~]` |
| [`linux-native-runner.md`](linux-native-runner.md) | Astra-Box на Ubuntu без WSL (`LocalRunner`, GUI + CLI) | `[ ]` |
| [`astra-knowledge-module.md`](astra-knowledge-module.md) | Модуль знания о программе ASTRA (`astra.py`): собрать контракт в одном месте | `[~]` |
| [`repo-quality-review.md`](repo-quality-review.md) | Обзор качества репозитория: сильные/слабые места, приоритеты | `[ ]` |
| [`spectrum-export-to-text.md`](spectrum-export-to-text.md) | `SpectrumModel.export_to_text`: нет `return`, двойная конвертация, `res` может быть не определён | `[ ]` |
| [`zip-guard-race-results.md`](zip-guard-race-results.md) | Валидация results-архива: `RaceModel`/`run/race_zip.py` — единый контракт открытия, убрать bare `except`+`print` | `[ ]` |
| [`trajectory-v2-performance.md`](trajectory-v2-performance.md) | Быстродействие `TrajectoryPlot_v2`: замеры, батчинг маркеров/кэш лучей/debounce (сделано), медленное чтение zip (осталось) | `[~]` |

### Выполнено (`done/`)

| Файл | Тема | Статус |
|---|---|---|
| [`done/duplicate-classes.md`](done/duplicate-classes.md) | Дубли классов (6 пар): `VerticalNavigationToolbar2Tk`, `TabViewBasic`, `InfoPanel`, `ComboBox`/`widgets.py`, `Navigator`, `TrajectoryPlotOptionWindows` | `[x]` |
| [`done/cosmetic-refactor-snake-case.md`](done/cosmetic-refactor-snake-case.md) | Косметический рефакторинг: snake_case + логичная структура модулей | `[x]` |
| [`done/headless-run-cli.md`](done/headless-run-cli.md) | Headless-запуск расчёта ASTRA (CLI): `tools/run_task.py`, `AstraJob` headless, таймаут | `[x]` |
| [`done/window-os-import.md`](done/window-os-import.md) | В `Window.py` не хватало `import os` (исправлено в 0.3.1) | `[x]` |
| [`done/main-py-unused-imports.md`](done/main-py-unused-imports.md) | Неиспользуемые импорты в `main.py` (удалены ruff-чисткой) | `[x]` |
| [`done/model-factory-workspace-api.md`](done/model-factory-workspace-api.md) | `ModelFactory` вызывал несуществующие функции модуля `WorkSpace` (живые вызовы → `nav.*`) | `[x]` |
| [`done/spectrum-v1-location-path.md`](done/spectrum-v1-location-path.md) | `_v1`-модули ссылались на удалённую `WorkSpace.get_location_path()` (`_v1` не поддерживаем) | `[x]` |
| [`done/legacy-duplicate-modules.md`](done/legacy-duplicate-modules.md) | Мёртвые дубли `AstraBox/Kernel.py`, `AstraBox/WSL.py` (удалены в фазе 5) | `[x]` |
| [`done/navigator-phase-2-design.md`](done/navigator-phase-2-design.md) | Фаза 2: `Navigator`/`LayerNavigator`/`WorkspaceNavigator` | `[x]` |
| [`done/model-layers-phase-3-design.md`](done/model-layers-phase-3-design.md) | Фаза 3B: слои владеют моделями (без `Storage`) | `[x]` |
| [`done/storage-adapter-phase-3-design.md`](done/storage-adapter-phase-3-design.md) | Фаза 3A: дизайн `storage.py` + адаптер совместимости (альтернатива, выбран вариант B) | `[x]` |
| [`done/consumer-migration-phase-4-design.md`](done/consumer-migration-phase-4-design.md) | Фаза 4: миграция потребителей (`App`/`Window`/`Pages`/`Views`/`RaceZip`) на адаптер | `[x]` |
| [`done/phase-5-cleanup-design.md`](done/phase-5-cleanup-design.md) | Фаза 5: удаление легаси, packaging, `AGENTS.md` | `[x]` |
| [`done/src-astra-box-navigator.md`](done/src-astra-box-navigator.md) | Пакет `src/astra_box` и замена `WorkSpace` на `Navigator` (фазы 0–5) | `[x]` |
