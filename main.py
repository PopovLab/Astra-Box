import sys
import tkinter as tk
from pathlib import Path

# Временный bootstrap: пакет src/astra_box ещё не включён в editable-установку
# (packaging — фаза 5). Пока добавляем src в sys.path.
_SRC = Path(__file__).resolve().parent / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

import AstraBox.App as App
import AstraBox.Window as Window
import AstraBox.History as History

if __name__ == '__main__':
    app = App.App()
    app.mainloop()
