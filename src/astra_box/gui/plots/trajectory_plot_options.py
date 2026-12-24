"""Общее окно настроек для графиков траекторий (v1 и v2).

Набор чекбоксов задаётся параметром ``checkboxes`` — списком пар
``(ключ опции, подпись)``; остальное (оси x/y, ползунок ``cut_index``,
модальность окна) одинаково для обоих форматов траекторий.
"""

import tkinter as tk
import tkinter.ttk as ttk


class CheckButtun(tk.Frame):
    def __init__(self, master, title, value, command):
        super().__init__(master)
        self.chkvar = tk.IntVar(name=title, value=value)
        chkbtn = tk.Checkbutton(self, text=title, variable=self.chkvar, command=command)
        chkbtn.pack(pady=5, side=tk.LEFT)

    def get(self):
        return self.chkvar.get() == 1


class TrajectoryPlotOptionWindows:
    def __init__(self, master, plot_options, checkboxes, on_update_options=None) -> None:
        self.master = master
        self.plot_options = plot_options
        self.checkboxes = checkboxes
        self.on_update_options = on_update_options
        self._checkbox_widgets = {}

    def show(self):
        win = tk.Toplevel(self.master)
        win.title("Settings")
        win.geometry("220x500")

        for key, label in self.checkboxes:
            widget = CheckButtun(win, label, self.plot_options[key], self.check_clicked)
            widget.pack(padx=5, pady=1, fill=tk.X)
            self._checkbox_widgets[key] = widget

        frame = tk.Frame(win)
        frame.pack(padx=5, pady=1, fill=tk.X)
        tk.Label(frame, text="x axis").pack(pady=5, side=tk.LEFT)
        self.combo1 = ttk.Combobox(frame, width=20)
        self.combo1.bind("<<ComboboxSelected>>", self.combo_selected1)
        self.combo1['values'] = self.plot_options['term_list']
        self.combo1.current(self.plot_options['term_list'].index(self.plot_options['x_axis']))
        self.combo1.pack(padx=5, pady=5, side=tk.LEFT, fill=tk.X)

        frame = tk.Frame(win)
        frame.pack(padx=5, pady=1, fill=tk.X)
        tk.Label(frame, text="y axis").pack(pady=5, side=tk.LEFT, fill=tk.X)
        self.combo2 = ttk.Combobox(frame, width=20)
        self.combo2.bind("<<ComboboxSelected>>", self.combo_selected2)
        self.combo2['values'] = self.plot_options['term_list']
        self.combo2.current(self.plot_options['term_list'].index(self.plot_options['y_axis']))
        self.combo2.pack(padx=5, pady=5, side=tk.LEFT, fill=tk.X)

        self.cut_index_var = tk.IntVar(value=self.plot_options['cut_index'])
        self.cut_index_var.trace_add('write', self.update_index)
        self.hs = tk.Scale(win,
                           variable=self.cut_index_var,
                           label='Cut index',
                           orient=tk.HORIZONTAL,
                           length=200,
                           tickinterval=100,
                           from_=1,
                           to=self.plot_options['max_index'])
        self.hs.pack(padx=5, pady=5, fill=tk.X)
        win.grab_set()
        win.focus_set()
        win.wait_window()

    def check_clicked(self):
        for key, widget in self._checkbox_widgets.items():
            self.plot_options[key] = widget.get()
        if self.on_update_options:
            self.on_update_options()

    def combo_selected1(self, *args):
        self.plot_options['x_axis'] = self.combo1.get()
        if self.on_update_options:
            self.on_update_options()

    def combo_selected2(self, *args):
        self.plot_options['y_axis'] = self.combo2.get()
        if self.on_update_options:
            self.on_update_options()

    def update_index(self, *args):
        self.plot_options['cut_index'] = self.cut_index_var.get()
        if self.on_update_options:
            self.on_update_options()
