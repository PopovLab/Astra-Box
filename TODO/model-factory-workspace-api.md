# ModelFactory вызывает несуществующие функции модуля WorkSpace

Статус: `[ ]`.

## Контекст

`WorkSpace` — это **класс** (`AstraBox/WorkSpace.py`), работа с ним идёт через
экземпляр (`work_space = self.winfo_toplevel().work_space`). Отдельных функций
уровня модуля `folder`, `folder_content`, `refresh_folder` больше нет.

При этом `AstraBox/Models/ModelFactory.py` вызывает их как функции модуля:

- `get()` → `WorkSpace.folder_content(model_kind)` (строка ~61);
- `get2()` → `WorkSpace.folder(model_kind)` (строка ~69);
- `delete_model()` → `WorkSpace.refresh_folder(...)` (строки ~118–138).

## Последствия

- `delete_model()` вызывается из UI — `AstraBox/Views/TextView.py:95`
  (`TextView.delete`). Файл модели уже удаляется (`model.path.unlink()`),
  после чего `WorkSpace.refresh_folder(...)` падает с `AttributeError` —
  список файлов в панели не обновляется, летит исключение.
- `get()` вызывается в старом пути RT v1 — `AstraBox/RaceZip.py:94`
  (`prepare_task_zip`, ветка `if task.rt is not None`).
- `get2()` не используется нигде (мёртвый код).

## Задачи

- [ ] `delete_model`: убрать обращение к `WorkSpace.refresh_folder`; обновлять
      панель через экземпляр workspace (как это уже делает `TextView.clone`:
      `work_space.refresh_folder(self.model.model_kind)`).
- [ ] Решить судьбу `get()`/`get2()`: либо переписать под экземпляр
      `WorkSpace` (передавать его аргументом), либо удалить как мёртвый код
      вместе с веткой RT v1.

## Открытые вопросы

- Нужен ли вообще старый путь RT v1 (`task.rt`) — или его можно удалить,
  оставив только FRTC v2 (`task.frtc` + `task.spectrum`)?

## Связь

- См. `spectrum-v1-location-path.md` — та же природа (модульный API `WorkSpace`).
