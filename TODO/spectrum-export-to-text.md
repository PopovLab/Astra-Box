# `SpectrumModel.export_to_text`: текст не возвращается (и двойная конвертация)

Статус: `[ ]` — не начато. Найдено при ruff-чистке (`F841` на `test = ...`).

## Контекст

`src/astra_box/models/spectrum_model.py:105-117`:

```python
def export_to_text(self):
    print('SpectrumModel.export_to_text')
    if self.spectrum:
        #return self.spectrum.load_spectrum_data(filename)
        res = self.spectrum.load_spectrum_data().bind(lambda base : self.spectrum_data_to_text(base))
    print(res)

    if isinstance(res, Success):
        spectrum_data = res.unwrap()
        self.spectrum_data_to_text(spectrum_data)

    else:
        return "Spectrum Data is not available"
```

Проблемы (по убыванию важности):

1. **Нет `return` в ветке успеха** → функция возвращает `None` (замечено
   ruff-ошибкой `F841` на неиспользуемой переменной; в чистке её просто убрали,
   логику не трогали).
2. **Двойная конвертация:** `bind` уже применяет `spectrum_data_to_text`, так что
   `res.unwrap()` — это готовая строка, а не `dict`; повторный вызов
   `spectrum_data_to_text(spectrum_data)` упадёт (`KeyError`/`TypeError`).
3. **`UnboundLocalError`:** если `self.spectrum` ложный, `res` не определён, и
   `print(res)` падает ещё до ветвлений.
4. **Метод сейчас нигде не вызывается:** `SpectrumModel.export_to_text` не
   используется ни в GUI, ни в `race_zip`/`task`. В `race_zip.py:100-105` (сборка
   `spectrum.dat`) живёт корректный паттерн:

   ```python
   spectrum_data = work_space.load_spectrum_data(spectrum_model)
   spectrum_text = spectrum_data.bind(lambda base: spectrum_model.spectrum_data_to_text(base))
   if is_successful(spectrum_text):
       zip.writestr(astra.SPECTRUM_DAT, spectrum_text.unwrap())
   ```

   Поэтому баг не проявляется в реальных прогонах — сломается, как только метод
   позовут (например, при экспорте `spectrum.dat` из модели/GUI).

## Задачи

- [ ] Решить контракт: `export_to_text() -> str` (как `get_text()`/`export_to_nml()`
      в конвенциях моделей) или `Result[str, Exception]` (как `returns`-код в
      `race_zip`).
- [ ] Исправить реализацию по образцу `race_zip.py:100-105`: один `bind`/проверка
      `is_successful`, корректный фолбек, без `print`.
- [ ] Покрыть headless-тестом: успех (строка спектра) + `spectrum is None` +
      ошибка `load_spectrum_data`.
- [ ] Проверить, нужен ли метод вообще (см. открытые вопросы).

## Открытые вопросы

- Нужен ли `SpectrumModel.export_to_text` как API: экспорт `spectrum.dat` уже
  делает `race_zip.py`, а вызовов в GUI нет. Если не нужен — проще удалить, чем
  чинить (вместе с `print('SpectrumModel.export_to_text')`).

## Связь

- `src/astra_box/run/race_zip.py:100-105` — корректный паттерн экспорта `spectrum.dat`.
- [`repo-quality-review.md`](repo-quality-review.md) — где всплыло (ruff-чистка
  наследия `models/`).
