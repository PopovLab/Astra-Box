# В Window.py не хватало import os

Статус: `[x]` (исправлено в 0.3.1, коммит `9ec977e`).

## Контекст

`AstraBox/Window.py` использовал `os.system(...)` в `open_doc` и
`os.startfile(...)` в `show_about`, но `import os` отсутствовал.
Вызов пункта меню «Help» приводил к `NameError`.

## Решение

Добавлен `import os` в начало `AstraBox/Window.py`.

## Связь

- Нет.
