# Мёртвые дубли: AstraBox/Kernel.py и AstraBox/WSL.py

Статус: `[x]` (закрыто фазой 5).

## Контекст

В проекте два набора модулей запуска ASTRA:

| Модуль | Статус |
|---|---|
| `core/kernel.py`, `core/wsl.py` | **АКТИВНЫЕ** (поток + loguru, `WSLRunner`) |
| `AstraBox/Kernel.py`, `AstraBox/WSL.py` | **УСТАРЕВШИЕ**, не импортируются |

`AstraBox/Kernel.py` импортирует `AstraBox.WSL`, но сам никем не импортируется.
Активный запуск идёт через `core.kernel` (`AstraBox/Pages/RunAstraPage.py`).

В 0.3.1 в оба файла добавлена шапка «УСТАРЕВШИЙ МОДУЛЬ».

## Последствия

- Путаница при чтении кода: непонятно, какой `Kernel`/`WSL` актуален.
- `AstraBox/Kernel.py` дополнительно сломан: вызывает `WorkSpace.folder(...)`
  как функцию модуля (строка ~205) — см. `model-factory-workspace-api.md`.

## Задачи

- [x] Удалить `AstraBox/Kernel.py` и `AstraBox/WSL.py` (убедившись, что
      действительно нет импортов: `grep -r "AstraBox.Kernel\|AstraBox.WSL"`).
- [x] Проверить, не осталось ли уникальной логики, которую стоит перенести
      в `core/` (например, `pack_task_results`, `sub_task_generaton`).

## Открытые вопросы

- Нужен ли мультизапуск (`task.exp == '*.*'`) из `AstraBox/Kernel.py`?
  В активном `core/kernel.py` эта ветка закомментирована.

## Связь

- `AGENTS.md`, раздел «Активная vs устаревшая реализация».
