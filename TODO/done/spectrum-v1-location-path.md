# `_v1`-модули ссылались на удалённую `WorkSpace.get_location_path()`

Статус: `[x]` — закрыто в фазе 4. Решение: **старый формат спектра (`_v1`)
не поддерживается**; обращение к workspace-пути заменено заглушкой с понятным
исключением.

## Что сделано

- [x] `AstraBox/Views/SpectrumView_v1.py` — `FileSourcePanel` берёт путь через
      `self.winfo_toplevel().work_space.join_path('spectrum_data')`.
- [x] `AstraBox/Models/SpectrumModel_v1.py` — `get_file_path()` при
      относительном пути больше не зовёт `WorkSpace.get_location_path()`, а
      бросает `NotImplementedError` с пояснением «формат `_v1` не
      поддерживается, используйте `SpectrumModel_v2`».
- [x] `_v1`-модуль и его проводка (`RTModel`, `RayTracingPage`, v1-ветка
      `RaceModel`) **заморожены**; удаление — отдельной задачей в фазе 5.

## Контекст

`WorkSpace.get_location_path()` закомментирована в `AstraBox/WorkSpace.py`, но
её по-прежнему вызывали модули старого формата спектров `_v1`:

- `AstraBox/Models/SpectrumModel_v1.py` — `get_file_path()`;
- `AstraBox/Views/SpectrumView_v1.py` — `FileSourcePanel`
  (`self.spectrum_folder = WorkSpace.get_location_path() / 'spectrum_data'`).

`_v1`-модули были «живые» для старого формата RT-модели, но по решению юзера
этот формат не поддерживается.

## Прежнее поведение

Любой вызов `get_file_path`/создание `SpectrumView_v1` приводил к
`AttributeError: module 'AstraBox.WorkSpace' has no attribute 'get_location_path'`.

## Текущее поведение

`NotImplementedError` с явным текстом — «формат `_v1` не поддерживается».
Пустая строка (`len(fn) < 1`) и абсолютные существующие пути обрабатываются как
раньше.

## Закрытые вопросы

- Хранить `spectrum_data` внутри workspace или рядом с исходным файлом спектра?
  Оставлено как `workspace/spectrum_data`; для `_v1` неактуально.

## Связь

- См. `model-factory-workspace-api.md` — родственная проблема (API `WorkSpace`).
