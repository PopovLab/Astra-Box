# Неиспользуемые импорты в main.py

Статус: `[ ]`.

## Контекст

`main.py` импортирует модули, которые не использует:

```python
import astra_box.gui.app as App
import astra_box.gui.window as Window    # не используется
import astra_box.history as history  # не используется
```

## Задачи

- [ ] Удалить `import astra_box.gui.window as Window` и
      `import astra_box.history as history`.

## Открытые вопросы

- Нет.

## Связь

- Нет.
