# Неиспользуемые импорты в main.py

Статус: `[x]` — сделано (ruff-чистка, коммит `2dc32d8`).

## Контекст

`main.py` импортировал модули, которые не использует:

```python
import astra_box.gui.app as App
import astra_box.gui.window as Window    # не используется
import astra_box.history as history  # не используется
```

## Задачи

- [x] Удалить `import astra_box.gui.window as Window` и
      `import astra_box.history as history` (и неиспользуемый `import tkinter as tk`),
      сделано автофиксом `ruff` (`F401`).

## Открытые вопросы

- Нет.

## Связь

- Нет.
