# _v1-модули ссылаются на удалённую WorkSpace.get_location_path()

Статус: `[~]` — исправлена точка в `SpectrumView_v1.py` (фаза 4),
осталась `SpectrumModel_v1.py` (фаза 5, шаг `Models`).

## Прогресс

- [x] `AstraBox/Views/SpectrumView_v1.py` — `FileSourcePanel` берёт путь через
      `self.winfo_toplevel().work_space.join_path('spectrum_data')`.
- [ ] `AstraBox/Models/SpectrumModel_v1.py:226` (`get_file_path`) — модель без
      ссылки на workspace; чинится в фазе 5 (шаг `Models/ModelFactory`).

## Контекст

Функция `WorkSpace.get_location_path()` закомментирована в
`AstraBox/WorkSpace.py` (сохранился только закомментированный блок).
Но её по-прежнему вызывают модули старого формата спектров `_v1`:

- `AstraBox/Models/SpectrumModel_v1.py:226` — `get_file_path()`:
  `p = WorkSpace.get_location_path() / 'spectrum_data' / p`
- `AstraBox/Views/SpectrumView_v1.py:89` —
  `self.spectrum_folder = WorkSpace.get_location_path() / 'spectrum_data'`

`_v1`-модули **живые**: используются для старого формата RT-модели —
`RTModel`, `RaceModel`, `RayTracingPage`, `SpectrumPage`.

## Последствия

Любой вызов `get_file_path`/создание `SpectrumView_v1` приводит к
`AttributeError: module 'AstraBox.WorkSpace' has no attribute 'get_location_path'`.

## Задачи

- [x] `SpectrumView_v1.py` — заменено на путь от экземпляра workspace.
- [ ] `SpectrumModel_v1.py:226` — заменить на путь от экземпляра workspace
      (нужно протащить workspace/nav в модель — фаза 5).
- [ ] Проверить, что путь к `spectrum_data` корректен для обоих форматов.

## Открытые вопросы

- Хранить `spectrum_data` внутри workspace или рядом с исходным файлом
  спектра? Сейчас ожидается `workspace/spectrum_data`.

## Связь

- См. `model-factory-workspace-api.md` — родственная проблема (API `WorkSpace`).
