import tkinter as tk
import tkinter.ttk as ttk




class InfoPanel(tk.Frame):
    def __init__(self, master, model) -> None:
        super().__init__(master) #, text= 'Race info')
        info = {
            'Exp:': model.task.exp,
            'Equ:': model.task.equ,
            'FRTC:': model.task.frtc,
            'Spectrum:': model.task.spectrum,
            }            
        for key, value in info.items():
            var = tk.StringVar(master= self, value=value)
            label = tk.Label(master=self, text=key)
            label.pack(side = tk.LEFT, ipadx=10)		
            entry = tk.Entry(self, width=20, textvariable= var, state='disabled')
            entry.pack(side = tk.LEFT)
