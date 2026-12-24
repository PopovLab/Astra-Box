import tkinter as tk
import tkinter.ttk as ttk

import numpy as np
import pandas as pd
from returns.pipeline import is_successful

from astra_box import astra
from astra_box.models.race_model import RaceModel
from astra_box.gui.results.tab_view_basic import TabViewBasic
from astra_box.gui.plots.spectrum_plot import SpectrumChart, ScatterPlot2D3D
from astra_box.gui.widgets.sheet_view import SheetView
from astra_box.gui.views.spectrum_view import OptionsPanel

class SpectrumTabView(TabViewBasic):
    
    def __init__(self, master, model: RaceModel) -> None:
        super().__init__(master, model)  

    def init_ui(self):
        print('create SpectrumView')
        self.spectrums = {}

        self.spectrums['origin'] = self.read_spectrum(astra.SPECTRUM_DAT)
        self.spectrums['full_spectrum'] = self.read_spectrum(astra.FULL_SPECTRUM_DAT)
        self.spectrums['spectrum_pos'] = self.read_spectrum(astra.SPECTRUM_POS_DAT)
        self.spectrums['spectrum_neg'] = self.read_spectrum(astra.SPECTRUM_NEG_DAT)

        if is_successful(self.race_model.spectrum_model):
            frtc = self.race_model.frtc_model.unwrap()
            self.nteta =  frtc.grill_parameters.ntet
            self.frtc_summary = self.make_frtc_summary(frtc)
        else:
            self.nteta =  float('nan')
            self.frtc_summary ="FRTC not avalible"

        if is_successful(self.race_model.spectrum_model):
            spectrum_model=  self.race_model.spectrum_model.unwrap()      
            plot = self.make_spectrum_plot(spectrum_model)
            plot.grid(row=0, column=0, padx=5, sticky=tk.N + tk.S + tk.E + tk.W)
            options_box = OptionsPanel(self, spectrum_model.spectrum, state='disabled')
            options_box.grid(row=1, column=0, padx=5, pady=5,sticky=tk.N + tk.S + tk.E + tk.W)         
        else:
            return tk.Label(master=self, text= self.race_model.spectrum_model.failure())
 
        txt = self.make_summary_text_box()
        txt.grid(row=2, column=0, padx=4, pady=4, sticky=tk.N + tk.S + tk.E + tk.W)
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)
    
    def read_spectrum(self, path):
        res = self.race_model.read_dat_no_header(path)
        if is_successful(res):
            spectr = res.unwrap()
            spectr = spectr.set_axis(['Ntor', 'Npol', 'Amp'], axis=1)
            if spectr['Ntor'][0] > spectr['Ntor'].iat[-1]:
                spectr = spectr.iloc[::-1]
            return spectr
        else:
            print(res)
            return None
        
    def make_frtc_summary(self, frtc):
        text = "------- FRTC parameters ----------\n"
        text +=  f"Freq: {frtc.physical_parameters.freq} "
        text +=  f"nr: {frtc.numerical_parameters.nr} "
        text +=  f"eps: {frtc.numerical_parameters.eps} \n"
        text +=  f"Zplus: {frtc.grill_parameters.Zplus} "
        text +=  f"Zminus: {frtc.grill_parameters.Zminus} "
        text +=  f"ntet: {frtc.grill_parameters.ntet} "
        text +=  f"nnz: {frtc.grill_parameters.nnz}"
        return text
    
    def make_spectrum_plot(self, spectrum_model):
        spectrum_kind = spectrum_model.spectrum.kind
        match spectrum_kind:
            case 'gauss_spectrum'|'spectrum_1D':
                plot = SpectrumChart(self, self.spectrums, self.nteta, show_summary=False)
            case 'scatter_spectrum'|'rotated_gaussian':
                plot = ScatterPlot2D3D(self, self.spectrums['origin'])
            case 'spectrum_2D':
                pass       
        return plot

    
    def make_spectrum_statistic(self):
        xsgs = 1e+13 # 1MW = 1e13 erg/s ( 1 mega watts)
        d = {}
        for key, s in self.spectrums.items():
            print('-----------')
            print(key)
            if s is not None:
                if type(s).__name__ == 'DataFrame':
                    print(type(s).__name__)
                    p = np.sum(s["Amp"])
                    r = s['Amp']
                    col = [r.size, p, f'{p/xsgs:.4f} MW', f'{self.nteta*p/xsgs:.4f} MW']
                else:
                    col = [s, '-', '-', '-']
                d[key] = pd.Series(col, index=["size", "sum", "beam", "total"])
        df = pd.DataFrame(d)

        return df.to_string(max_rows = 6) + '\n'

    def make_summary_text_box(self):
        text=  self.make_spectrum_statistic()
        text_box = tk.Text(self, height = 8, width = 50)
        text_box.insert(tk.END, text)
        text_box.insert(tk.END, self.frtc_summary)
        text_box.config(state='disabled')
        return text_box
    
