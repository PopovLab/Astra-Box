# `ModelFactory` вызывал несуществующие функции модуля `WorkSpace`

Статус: `[x]` — закрыто в фазе 4. Все живые потребители `ModelFactory` ушли на
`WorkspaceNavigator`; оставшийся код `ModelFactory.py` мёртв и удаляется в
фазе 5.

## Что было

`WorkSpace` — класс, работа с ним шла через экземпляр. Но
`AstraBox/Models/ModelFactory.py` вызывал функции уровня модуля
`folder_content`/`folder`/`refresh_folder`, которых больше нет:

- `get()` → `WorkSpace.folder_content(model_kind)` (строка ~61);
- `get2()` → `WorkSpace.folder(model_kind)` (строка ~69);
- `delete_model()` → `WorkSpace.refresh_folder(...)` (строки ~118–138).

## Что сделано (фаза 4)

- [x] `delete_model`: живого вызова не осталось — `Views/TextView.delete`
      удалён ещё в шаге 3 (метод был мёртв), `Pages/*` в `ModelFactory` не
      ходят.
- [x] `get()`: единственный живой вызов — `RaceZip.py` (ветка RT v1) —
      переведён на `work_space.nav.layer_for('RTModel').load(task.rt)`.
- [x] `get2()`, `create_model('exp'/'equ'/'sbr')`, `clone_model` — мёртвые,
      не переносились.
- [x] Открытый вопрос «нужен ли RT v1» — решён: формат `_v1` **не
      поддерживаем**, старый `SpectrumModel_v1` заморожен
      (см. `done/spectrum-v1-location-path.md`).

## Остаток

`AstraBox/Models/ModelFactory.py` ещё лежит на диске (его импортит легаси
`AstraBox/Kernel.py`, который в фазе 4 не трогаем). Удаление обоих —
фаза 5.

## Связь

- См. `done/spectrum-v1-location-path.md` — та же природа (модульный API
  `WorkSpace`).
- [`consumer-migration-phase-4-design.md`](consumer-migration-phase-4-design.md)
  — план миграции.
