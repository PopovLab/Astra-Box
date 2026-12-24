# Неиспользуемые импорты в main.py

Статус: `[ ]`.

## Контекст

`main.py` импортирует модули, которые не использует:

```python
import astra_box.gui.App as App
import astra_box.gui.Window as Window    # не используется
import astra_box.History as History  # не используется
```

## Задачи

- [ ] Удалить `import astra_box.gui.Window as Window` и
      `import astra_box.History as History`.

## Открытые вопросы

- Нет.

## Связь

- Нет.
