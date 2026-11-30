# Changelog for Astra-Box

## [Unreleased]

### Changed

- окружение переведено на Python 3.14: `requires-python = ">=3.14"` в
  `pyproject.toml`/`uv.lock`, добавлен `.python-version` (3.14); `.venv`
  пересоздан на CPython 3.14.7

## [0.3.3] - 2026-11-30

### Removed

- удалён устаревший стек ray tracing: `RTModel`, `SpectrumModel_v1`,
  `SpectrumView_v1`, `RayTracingPage`, `RTResultPlot`, вкладки RT в просмотре
  результатов; из `Task` убрано поле `rt`, из workspace — слой `ray_tracing`
- архивы результатов старого формата (v1) больше не открываются

### Changed

- packaging: `astra_box` включён в editable-установку
  (`[tool.hatch.build.targets.wheel] packages` в `pyproject.toml`);
  убран bootstrap `src` из `sys.path` в `main.py`/`tools/smoke_test.py`

## [0.3.2] - 2026-11-28

### Fixed

- вертикальный тулбар графиков обрезался на matplotlib 3.11
  (фрейм тулбара фиксирует высоту 50 px); возвращён авто-размер

### Changed

- обновлены зависимости (`uv lock --upgrade`): numpy 2.5, matplotlib 3.11,
  pandas 2.3, pydantic 2.14, returns 0.30 и др.

### Added

- headless-тесты `tests/` (pytest) и шаг pytest в DoD (`AGENTS.md`)
- `uv.lock` добавлен в git

## [0.3.1] - 2026-11-27

### Added

- подготовка репозитория к работе с ИИ-агентом: `AGENTS.md` с картой проекта,
  конвенциями и правилами; headless smoke-тест `tools/smoke_test.py`

### Fixed

- добавлен отсутствовавший `import os` в `AstraBox/Window.py`
- убран `SyntaxWarning` в устаревшем модуле `AstraBox/WSL.py`

### Changed

- помечены как устаревшие `AstraBox/Kernel.py` и `AstraBox/WSL.py`
  (актуальная реализация — `core/kernel.py`, `core/wsl.py`)

## [0.3.0] - 2026-03-31

### Added

- использую отдельный поток для запуска ASTRA
- рефакториг модулей WorkSpace, Kernel и WSL
- рефакторинг класса App. Скрываю главное окно и искользую новое окно Toplevel для главного окна

### Fixed


## [0.2.5] - 2026-03-31

### Fixed

- рефакторинг класса workspace
- сделал обработку ошибки при отсутствии папки workaspace


## [0.2.4] - 2026-01-22

### Added

- начал делать рисование равновесия плазмы
- сделел обрезание спектров по нижней границе для Scatter и 2D спектров
- сделал оконное прорежевание двемерных спектров. 
- теперь использую формат nml 
- пофискил перехват ошибок при считывании неправильного спектра

## [0.2.3] - 2025-12-22

### Added

- новые опции max_number_of_traj  and max_size_of_traj 
- сделал новую обработку исключений при подготовке расчета, теперь они пишутся в лог
- сделал сворачивающиеся папки
- show_power_density2 - цвет - равен мощности луча
- добавил обработку исключений при считывании спектров

### Fixed

- починил чтение нового спектра в ScatterSpectrumView
- поправил ширину ScatterPlot3D

### Removed

- ## [0.2.1] - 2024-11-6
  
  Версия заморожена в ветке v0.2.1.

### Added

- добавил changelog.md
- добавил новые опции в конфигурацию frtc
- показываю README при открытии workspace

### Fixed

- исправил какой-то критический баг из версии v0.2.0

## [0.2.0] - 2024-10

### Added

- новая версия рабочего пространства для FRTC-v6
- обмен параметрами с кодом FRTC с помощью файла parameters.nml
- frtc - для хранения файлов с параметрами frtc
- spectrum - для спектров
- spectrumdata собственно для данных спектра

### Removed

- удален запуска из FRTC-v5. Только просмотр уже созданых архивов

## [0.1.0] - 2024-09

Версия заморожена в ветке v0.1.0.
В ней оставлена возможность запуска для FRTC-v5

## [x.y.z] - 2022-2024

Досторическая версия. Собственно поиск концеппции приложения

### Added

- создание базового функцианала.
- запуск и взаимодействие с ASTRA под WSL

### Fixed

- отказ от неправильных решений.
