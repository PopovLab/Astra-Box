import tkinter as tk
import tkinter.ttk as ttk
import tkinter.messagebox as messagebox
from tkinter import filedialog

from astra_box.gui.window import Windows
from astra_box.appdata import history
from astra_box.workspace.compat import WorkspaceAdapter
from astra_box.workspace.layers import WorkspaceNavigator

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        work_space_location = history.get_last()  
        self.withdraw()
  
        style = ttk.Style()
        # стиль для кнопок
        # Justify to the left [('Button.label', {'sticky': 'w'})]
        style.layout("TButton", [('Button.button', {'sticky': 'nswe', 'children': [('Button.focus', {'sticky': 'nswe', 'children': [('Button.padding', {'sticky': 'nswe', 'children': [('Button.label',
            {'sticky': 'w'})]})]})]})])

        style.configure('AstraRun.Toolbutton', 
                        background='black', 
                        foreground='red',
                        padding= 9,  #{'padx': 5, 'pady': 10},
                        font=('Helvetica', 12))
        
        style.map('AstraRun.Toolbutton',
          background=[('pressed', '#c0c0c0'),
                       ('active', '#e0e0e0'),
                       ('focus', "#15e938"),
                       ('selected', "#0C0E0D")])

        style.configure('Toolbutton', 
                        foreground= 'black', 
                        backgound= 'red',
                        padding= 9,  #{'padx': 5, 'pady': 10},
                        font=('Helvetica', 12))
        
        style.configure("Header.TLabel",
                        foreground='navy',
                        backgound = 'red',
                        padding=8,
                        font=('Helvetica', 12))
                
        self.create_window(work_space_location)
      
    def create_window(self, work_space_location):
        """Creates a new application window."""

        if not work_space_location:
            # Нет истории — просим выбрать рабочую папку (раньше здесь
            # создавался сломанный пустой WorkSpace()).
            work_space_location = filedialog.askdirectory(
                title="ASTRA Box — выберите рабочую папку"
            )
            if not work_space_location:
                messagebox.showinfo("Astra Box", "Рабочая папка не выбрана.")
                self.destroy()
                return

        work_space = WorkspaceAdapter(WorkspaceNavigator(work_space_location))
        history.add_new(work_space_location)

        window = Windows(self, work_space)

        window.protocol("WM_DELETE_WINDOW", lambda: self._on_window_closed(window))

    def _on_window_closed(self, window):
        """Window close handler"""
        if messagebox.askokcancel("Quit", "Do you want to quit?"):
            window.save_geometry()
            window.destroy()
            self.destroy()
            

    


