import os 
from pathlib import Path
import tkinter as tk
from tkinter import messagebox
import tkinter.ttk as ttk
from tkinter import filedialog as fd
from matplotlib import cm
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
from returns.result import Success, Failure, Result

from astra_box.gui.widgets import ui_element
from astra_box.models.spectrum import BaseSpectrum, GaussSpectrum, ScatterSpectrum, Spectrum1D, Spectrum2D
from astra_box.gui.plots.spectrum_plot import ScatterPlot
from astra_box.gui.plots.spectrum_plot import RotatedSpectrumPlot
from astra_box.gui.plots.spectrum_plot import ScatterPlot3D
from astra_box.gui.plots.spectrum_plot import Plot2DArray
from astra_box.gui.plots.spectrum_plot import SpectrumPlot
from astra_box.gui.plots.spectrum_plot import ScatterPlot2D3D
from astra_box.models.spectrum_model import SpectrumModel
import astra_box.gui.widgets.widgets as widgets


class OptionsPanel(tk.Frame):
    def __init__(self, master, section: BaseSpectrum, state:str= 'normal' ) -> None:
            super().__init__(master)
            self.section = section
            count=0
            schema= section.model_json_schema()['properties']
            print(schema)
            ui_element.LABEL_WIDTH = None
            for name, value in section:
                print(name)
                if name != 'kind' and name != 'source':
                    e = ui_element.construct(self, name, value, schema[name], self.observer, state)
                    e.grid(row=0, column= count, padx=5, sticky=tk.N + tk.S + tk.E + tk.W)
                    count = count + 1

    def observer(self, name, value):
        print(f'{name} {value}')
        setattr(self.section, name, value)

class GaussianSpectrumView(tk.LabelFrame):
    def __init__(self, master, model:SpectrumModel) -> None:
        super().__init__(master, text='Gaussian Spectrum')        

        self.model = model
        self.label = ttk.Label(self,  text=f'Spectrum View')
        self.label.grid(row=0, column=0, padx=5, pady=5,sticky=tk.N + tk.S + tk.E + tk.W)  

        self.options_box = OptionsPanel(self, self.model.spectrum)
        self.options_box.grid(row=0, column=0, padx=5, pady=5,sticky=tk.N + tk.S + tk.E + tk.W) 
        btn = ttk.Button(self, text= 'Generate', command=self.generate)
        btn.grid(row=3, column=1, padx=5, pady=5,sticky=tk.N + tk.S + tk.E + tk.W)  
        self.columnconfigure(0, weight=1)        
        self.generate()
        self.rowconfigure(2, weight=1)
 
    def generate(self):
        res = self.model.spectrum.get_spectrum_data()
        if isinstance(res, Success):
            s_d = res.unwrap()
            self.spectrum_plot = SpectrumPlot(self, s_d['Ntor'], s_d['Amp']  )
            self.spectrum_plot.grid(row=1, column=0, rowspan=12,  padx=5, pady=5,sticky=tk.N + tk.S + tk.E + tk.W)  


class FileSourcePanel(tk.Frame):
    def __init__(self, master, spectrum: Spectrum1D | Spectrum2D | ScatterSpectrum, on_select_source = None) -> None:
        super().__init__(master)
        self.on_select_source = on_select_source
        self.path_var = tk.StringVar(master= self, value=spectrum.source)
        label = tk.Label(master=self, text='Source:')
        label.pack(side = tk.LEFT, padx=2)		
        entry = tk.Entry(self, width=65, textvariable= self.path_var)
        entry.pack(side = tk.LEFT, padx=2)
        btn1 = ttk.Button(self, text= 'Select file', command=self.select_file)
        btn1.pack(side = tk.LEFT, padx=10)   

    def load_file(self):
        if self.on_select_source:
            self.on_select_source(self.path_var.get())

    def get_work_space(self) :
        return self.winfo_toplevel().work_space # type: ignore
    
    def select_file(self):
        spectrum_folder = self.get_work_space().join_path('spectrum_data').value_or("")
        print(spectrum_folder)
        filename = fd.askopenfilename(initialdir= spectrum_folder)
        self.update() # An update is needed to avoid freezes.
        if len(filename) < 1 : return
        fp = Path(filename)
        if fp.is_relative_to(spectrum_folder):
            filename = fp.name
        if self.on_select_source:
            if self.on_select_source(filename):
                self.path_var.set(filename)


class Spectrum1DView(tk.LabelFrame):
    def __init__(self, master, model: SpectrumModel) -> None:
        super().__init__(master, text='Spectrum 1D')        
        self.spectrum_plot = None
        self.model = model
        self.label = ttk.Label(self,  text=f'Spectrum View')
        self.label.grid(row=0, column=0, padx=5, pady=5,sticky=tk.N + tk.S + tk.E + tk.W)  

        self.control_panel = FileSourcePanel(self, self.model.spectrum, self.load_source)
        self.control_panel.grid(row=0, column=0, padx=5, pady=5,sticky=tk.N + tk.S + tk.E + tk.W) 

        self.options_box = OptionsPanel(self, self.model.spectrum)
        self.options_box.grid(row=1, column=0, padx=5, pady=5,sticky=tk.N + tk.S + tk.E + tk.W) 
        
        p = self.get_work_space().get_spectrum_dat_file_path(self.model.spectrum.source)     
        res = p.bind(lambda base: self.model.load_spectrum_data(base))
        if isinstance(res, Success):
            spectrum_data = res.unwrap()
            self.spectrum_plot = SpectrumPlot(self, spectrum_data['Ntor'], spectrum_data['Amp']  )
            self.spectrum_plot.grid(row=2, column=0,  rowspan=3, padx=5, pady=5,sticky=tk.N + tk.S + tk.E + tk.W)      
        else:
            label = ttk.Label(self, text= res.failure(), width=20)
            label.grid(row=2, column=0, padx=5, pady=5,sticky=tk.N + tk.S + tk.E + tk.W)  

        self.columnconfigure(0, weight=1)        
        self.rowconfigure(2, weight=1)        

    def get_work_space(self) :
        return self.winfo_toplevel().work_space # type: ignore
    
    def load_source(self, filename: str) -> bool:
        p = self.get_work_space().get_spectrum_dat_file_path(filename)     
        res = p.bind(lambda base: self.model.load_spectrum_data(base))
        if isinstance(res, Success):
            spectrum_data = res.unwrap()
            if self.spectrum_plot:
                self.spectrum_plot.destroy()            
            self.spectrum_plot = SpectrumPlot(self, spectrum_data['Ntor'], spectrum_data['Amp']  )
            self.spectrum_plot.grid(row=2, column=0,  rowspan=3, padx=5, pady=5,sticky=tk.N + tk.S + tk.E + tk.W)     
            self.model.spectrum.set_source(filename)    
            return True
        else:
            messagebox.showinfo(title="Ошибка чтения спектра", message= res.failure() )
            return False     


class Spectrum2DView(tk.LabelFrame):
    def __init__(self, master, model:SpectrumModel ) -> None:
        super().__init__(master, text='Spectrum 2D')        
        self.spectrum_data = None
        self.model = model
        self.numper_points = tk.IntVar(self, value=0) 
        self.label = ttk.Label(self,  text=f'Spectrum View')
        self.label.grid(row=0, column=0, padx=5, pady=5,sticky=tk.N + tk.S + tk.E + tk.W)  

        self.control_panel = FileSourcePanel(self, self.model.spectrum, self.on_set_file_name)
        self.control_panel.grid(row=0, column=0, padx=5, pady=5,sticky=tk.N + tk.S + tk.E + tk.W) 

        #self.options_box = OptionsPanel(self, self.model.spectrum)
        #self.options_box.grid(row=1, column=0, padx=5, pady=5,sticky=tk.N + tk.S + tk.E + tk.W) 

        filter_pabel= self.make_filter_panel()
        filter_pabel.grid(row=2, column=0, sticky=tk.W)
        p = self.get_work_space().get_spectrum_dat_file_path(self.model.spectrum.source)   
        res = p.bind(lambda base: self.model.load_spectrum_data(base))
        if isinstance(res, Success):
            spectrum_data = res.unwrap()
            self.numper_points.set(spectrum_data['Nz'].size)
            self.spectrum_plot = Plot2DArray(self, spectrum_data)
            self.spectrum_plot.grid(row=3, column=0, padx=5, pady=5,sticky=tk.N + tk.S + tk.E + tk.W)  
        else:
            label = ttk.Label(self, text= res.failure(), width=20)
            label.grid(row=3, column=0, padx=5, pady=5,sticky=tk.N + tk.S + tk.E + tk.W)     
                    
        self.columnconfigure(0, weight=1)        
        self.rowconfigure(3, weight=1)        

    def make_filter_panel(self):
        panel = tk.Frame(self)
        tk.Label(panel, text="Threshold").pack(side=tk.LEFT, padx=6, pady=6)
        self.thresh_var = tk.DoubleVar(self, value=0.0) 
        tk.Entry(panel, width=15, textvariable= self.thresh_var).pack(side=tk.LEFT, padx=6, pady=6)       

        tk.Label(panel, text="Window").pack(side=tk.LEFT, padx=6, pady=6)
        self.window_var = tk.StringVar(self, value="none") # Set an initial value
        options = ("none", "[2x2]", "[3x3]", "[5x5]")
        ttk.Combobox(panel, textvariable= self.window_var, values= options, width=10, state="readonly" ).pack(side=tk.LEFT,padx=6, pady=6)

        tk.Label(panel, text="Factor").pack(side=tk.LEFT, padx=6, pady=6)
        self.factor_var = tk.DoubleVar(self, value=0.5) 
        tk.Entry(panel, width=15, textvariable= self.factor_var).pack(side=tk.LEFT, padx=6, pady=6)       

        ttk.Button(panel, text='Apply filter', command= self.apply_filter).pack(side=tk.LEFT, padx=6, pady=6)
        tk.Label(panel, text="Number of points").pack(side=tk.LEFT, padx=6, pady=6)
        tk.Entry(panel, width=5, textvariable= self.numper_points, state='readonly').pack(side=tk.LEFT, padx=6, pady=6)        
        ttk.Button(panel, text='Export to file', command= self.export_to_file).pack(side=tk.LEFT, padx=6, pady=6)
        return panel

    def get_work_space(self) :
        return self.winfo_toplevel().work_space # type: ignore
        
    def apply_filter(self):
        filter= {
            'threshold'  : self.thresh_var.get(),
            'window' : self.window_var.get(),
            'factor' : self.factor_var.get()
        }
        np = self.spectrum_plot.apply_filter(filter)
        self.numper_points.set(np)

    def export_to_file(self):
        filter= {
            'threshold'  : self.thresh_var.get(),
            'window' : self.window_var.get(),
            'factor' : self.factor_var.get()
        }
        self.spectrum_plot.export_to_file(filter)

    def on_set_file_name(self, filename:str) -> bool:
        p = self.get_work_space().get_spectrum_dat_file_path(filename)     
        res = p.bind(lambda base: self.model.load_spectrum_data(base))
        if isinstance(res, Success):
            spectrum_data = res.unwrap()
            self.spectrum_plot = Plot2DArray(self, spectrum_data)
            self.spectrum_plot.grid(row=3, column=0, padx=5, pady=5,sticky=tk.N + tk.S + tk.E + tk.W)     
            self.model.spectrum.set_source(filename)   
            return True
        else:
            messagebox.showinfo(title="Ошибка чтения спектра", message=  res.failure() )
            return False

        
class ScatterSpectrumView(tk.LabelFrame):
    def __init__(self, master, model:SpectrumModel) -> None:
        super().__init__(master, text='Scatter Spectrum')        
        self.model = model

        self.control_panel = FileSourcePanel(self, self.model.spectrum, self.on_load_file)
        self.control_panel.grid(row=0, column=0, padx=5, pady=5,sticky=tk.N + tk.S + tk.E + tk.W) 

        p = self.get_work_space().get_spectrum_dat_file_path(self.model.spectrum.source)   
        res = p.bind(lambda base: self.model.load_spectrum_data(base))

        if isinstance(res, Success):
            spectrum_data = res.unwrap()
            self.numper_points = tk.IntVar(self, value=len(spectrum_data['Amp'])) 
            level_panel = self.make_threshold_panel()
            level_panel.grid(row=1, column=0, columnspan=2, sticky=tk.W)              
            self.spectrum_plot = ScatterPlot2D3D(self, spectrum_data)
            self.spectrum_plot.grid(row=2, column=0, columnspan= 2, padx=5, pady=5,sticky=tk.N + tk.S + tk.E + tk.W)             

        self.columnconfigure(0, weight=1)        
        self.rowconfigure(2, weight=1)    
 
    def get_work_space(self) :
        return self.winfo_toplevel().work_space # type: ignore
    
    def on_load_file(self, filename)-> bool:
        p = self.get_work_space().get_spectrum_dat_file_path(filename)     
        res = p.bind(lambda base: self.model.load_spectrum_data(base))
        if isinstance(res, Success):
            spectrum_data = res.unwrap()
            self.spectrum_plot = ScatterPlot2D3D(self, spectrum_data)
            self.spectrum_plot.grid(row=2, column=0, columnspan= 2, padx=5, pady=5,sticky=tk.N + tk.S + tk.E + tk.W) 
            self.model.spectrum.set_source(filename)   
            return True
        else:
            messagebox.showinfo(title="Ошибка чтения спектра", message= res.failure())
            return False

    def make_threshold_panel(self):
        panel = tk.Frame(self)
        tk.Label(panel, text="Threshold").pack(side=tk.LEFT, padx=6, pady=6)
        self.threshold_var = tk.DoubleVar(self, value=0.0) 
        tk.Entry(panel, width=20, textvariable= self.threshold_var).pack(side=tk.LEFT, padx=6, pady=6)        
        ttk.Button(panel, text='Apply threshold', command= self.apply_threshold).pack(side=tk.LEFT, padx=6, pady=6)
        tk.Label(panel, text="Number of points").pack(side=tk.LEFT, padx=6, pady=6)
        tk.Entry(panel, width=10, textvariable= self.numper_points, state='readonly').pack(side=tk.LEFT, padx=6, pady=6)        
        ttk.Button(panel, text='Save file', command= self.save_file).pack(side=tk.LEFT, padx=6, pady=6)
        return panel
    
    def apply_threshold(self):
        threshold = self.threshold_var.get()
        print(threshold)
        np = self.spectrum_plot.apply_threshold(threshold)
        self.numper_points.set(np)

    def save_file(self):
        threshold = self.threshold_var.get()
        print(threshold)
        self.spectrum_plot.save_file(threshold)