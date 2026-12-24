
from tkinter import ttk


class TabViewBasic(ttk.Frame):
    """Базовый виджет с ленивой инициализацией по событию видимости.

    При первом показе вызывает ``init_ui()`` подкласса; ``model`` сохраняется
    в ``self.race_model`` (общее имя для всех наследников).
    """

    def __init__(self, master, model) -> None:
        super().__init__(master)  
        self.race_model = model

        self.first_time = True
        self.bind('<Visibility>', self.visibilityChanged)
    
    def visibilityChanged(self, event):
        if self.first_time:
            self.first_time = False
            self.init_ui()

    def init_ui(self):
        print('init TabViewBasic')
        pass