import tkinter as tk
import tkinter.ttk as ttk
import numpy as np
import pandas as pd
import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib import collections

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from astra_box.gui.plots.vertical_toolbar import VerticalNavigationToolbar2Tk
import astra_box.gui.widgets.image_button as image_button
from astra_box.models.trajectory_model import TrajectoryModel

from astra_box.gui.widgets.slider import Slider
from astra_box.gui.plots.trajectory_plot_options import TrajectoryPlotOptionWindows

CHECKBOXES = [
    ('show_grid', 'show grid'),
    ('show_marker', 'show marker'),
    ('show_axis_labels', 'show axis labels'),
    ('show_graph', 'show graph'),
    ('show_trajectory', 'show trajectory'),
    ('show_power_density', 'show power density'),
    ('show_power_density2', 'show power density2'),
]

# Флаги, изменение которых требует пересборки сетки осей (mosaic).
PLOT_FLAGS = (
    'show_graph',
    'show_trajectory',
    'show_power_density',
    'show_power_density2',
    'show_axis_labels',
)

def default_plot_options():
    return { 
        'show_grid' : False,
        'show_marker' : False,
        'show_axis_labels' : False,
        'show_graph' : False,
        'show_trajectory' : True,
        'show_power_density' : False,
        'show_power_density2' : False,
        'term_list' : [],
        'x_axis' : 'theta',
        'y_axis' : 'N_par',
        'cut_index' : 1000,
        'max_index' : 2000
    }
class TrajectoryPlot_v2(ttk.Frame):

    def __init__(self, master, traj_model: TrajectoryModel, plasma_bound) -> None:
        super().__init__(master)  
        self.plasma_bound = plasma_bound
        self.time_stamp = traj_model.time_stamp
        self.traj_model = traj_model
        self.plot_options = default_plot_options()
        self.traj_model.update_theta_interval()
        self.traj_model.update_spectrum_interval()
        self.min_theta = self.traj_model.min_theta
        self.max_theta = self.traj_model.max_theta
        self.min_spectrum_index = self.traj_model.min_spectrum_index
        self.max_spectrum_index = self.traj_model.max_spectrum_index

        self.plot_options['term_list'] =  self.traj_model.get_term_list()
        self.plot_options['max_index'] =  max([len(x['traj']) for x in self.traj_model.traj_series if x['mbad'] == 0] )
        self.plot_options['cut_index'] = self.plot_options['max_index']
        self.show_graph = self.plot_options['show_graph']
        self.show_trajectory = self.plot_options['show_trajectory']
        self.show_power_density = self.plot_options['show_power_density']
        self.show_power_density2 = self.plot_options['show_power_density2']
        self.show_axis_labels = self.plot_options['show_axis_labels']
        # Make a list of colors cycling through the default series.
        self.colors = plt.rcParams['axes.prop_cycle'].by_key()['color']
        self.colormaps = mpl.colormaps['nipy_spectral'] # plasma, tab20, gist_rainbow, rainbow

        self.label1 = tk.Label(master=self, text=f'Theta ({self.traj_model.min_theta}, {self.traj_model.max_theta})')
        self.label1.grid(row=0, column=1, padx=5, sticky=tk.N + tk.S + tk.E + tk.W) 

        if self.traj_model.max_theta>self.traj_model.min_theta:
            slider1 = Slider(self, height = 35, width=330,
                            min_val = self.min_theta, 
                            max_val =  self.max_theta, 
                            init_lis = [self.min_theta, self.max_theta], 
                            show_value = True)
            slider1.grid(row=1, column=1,  sticky=tk.N + tk.S + tk.E + tk.W) 
            slider1.setValueChageCallback(self.update_theta)

        ms = self.traj_model.min_spectrum_index
        gs = self.traj_model.max_spectrum_index
        self.label2 = tk.Label(master=self, text=f'Spectrum ({ms}, {gs})')
        self.label2.grid(row=0, column=2, padx=5, sticky=tk.N + tk.S + tk.E + tk.W) 
        slider2 = Slider(self, height = 35, width=330, min_val = ms, max_val = gs, init_lis = [ms,gs], show_value = True)
        slider2.grid(row=1, column=2, sticky=tk.N + tk.S + tk.E + tk.W) 
        slider2.setValueChageCallback(self.update_spectrum_index)

        self.fig = plt.figure(figsize=(6,6))
        #self.fig.title(time_stamp)
        self.init_axis()
        self.draw_all()
        self.canvas = FigureCanvasTkAgg(self.fig, self)
        self.canvas.draw()

        self.canvas.get_tk_widget().grid(row=2, column=1,columnspan=2, rowspan= 3, sticky=tk.N + tk.S + tk.E + tk.W)
        #toobar = NavigationToolbar2Tk(self.canvas, self, pack_toolbar=False)
        #toobar.grid(row=0, column=0, sticky=tk.W)
        tb = VerticalNavigationToolbar2Tk(self.canvas, self)
        tb.update()
        tb.grid(row=2, column=0, sticky=tk.N)    
        lbl = tk.Label(master=self, text='v2')
        lbl.grid(row=3, column=0, sticky=tk.N) 
        btn = image_button.create(self, 'gear.png', self.show_option_windows)
        btn.grid(row=4, column=0, sticky=tk.N) 
        self.columnconfigure(1, weight=1)
        self.columnconfigure(2, weight=1)
        self.rowconfigure(2, weight=1)

    def save_figure(self, file_name):
        self.fig.savefig(file_name)

    def update_spectrum_index(self, vals):
        self.min_spectrum_index = vals[0]
        self.max_spectrum_index = vals[1]
        #self.label2.config(text = f'Spectrum {self.min_spectrum_index}, {self.max_spectrum_index}')
        self.update()

    def update_theta(self, vals):
        self.min_theta = vals[0]
        self.max_theta = vals[1]
        #self.label1.config(text = f'Theta ({self.min_theta}, {self.max_theta}')
        self.update()

    def init_axis(self):
        top_row = []
        if self.show_trajectory:
            top_row.append('trajectory')
        if self.show_power_density:
            top_row.append('power')
        if self.show_power_density2:
            top_row.append('power2')

        mosaic = []
        if top_row:
            mosaic.append(top_row)
        if self.show_graph:
            mosaic.append(['graph'] * max(len(top_row), 1))

        self.axd = self.fig.subplot_mosaic(mosaic) if mosaic else {}

    def draw_all(self, save_lim= False):
        if self.show_graph:
            self.draw_graphics(self.axd['graph'])

        if self.show_trajectory:
            ax = self.axd['trajectory']
            ax.set_title(self.time_stamp, fontsize=10)
            ax.axis('equal')
            self.draw_trajectory(ax, save_lim)

        if self.show_power_density:
            ax = self.axd['power']
            ax.set_title(self.time_stamp, fontsize=10)
            ax.axis('equal')
            self.draw_power_density(ax)

        if self.show_power_density2:
            ax = self.axd['power2']
            ax.set_title(self.time_stamp, fontsize=10)
            ax.axis('equal')
            self.draw_power_density2(ax)

    def clear_axis(self):
        for key, ax in self.axd.items():
            if ax:
                ax.remove()

    def show_option_windows(self):
        self.option_windows = TrajectoryPlotOptionWindows(
            self, self.plot_options, CHECKBOXES, self.update_plot_options
        )
        self.option_windows.show()

    def update_plot_options(self):
        old_flags = {key: getattr(self, key) for key in PLOT_FLAGS}
        for key in PLOT_FLAGS:
            setattr(self, key, self.plot_options[key])
        need_update_fig = any(
            old_flags[key] != getattr(self, key) for key in PLOT_FLAGS
        )

        if need_update_fig:
            self.clear_axis()
            self.init_axis()

        self.draw_all()
        self.canvas.draw()

    def divider(self, ray: pd.DataFrame, x_axis: str, y_axis: str):
        """Сегменты луча и точки маркеров driver==2 / driver==4."""
        if x_axis == 'index':
            x_series = ray.index
        else:
            x_series = ray[x_axis]
        curve = np.column_stack([x_series, ray[y_axis]])

        driver4_points = np.empty([0, 2], dtype=float)
        driver2_points = np.empty([0, 2], dtype=float)
        if self.plot_options['show_marker']:
            if 'driver' in ray.columns:
                ray2 = ray[ray['driver'] == 2]
                ray4 = ray[ray['driver'] == 4]
                driver4_points = np.column_stack([
                    ray4.index if x_axis == 'index' else ray4[x_axis],
                    ray4[y_axis],
                ])
                driver2_points = np.column_stack([
                    ray2.index if x_axis == 'index' else ray2[x_axis],
                    ray2[y_axis],
                ])
            else:
                driver2_points = curve
        return curve, driver2_points, driver4_points

    def _draw_ray_collection(self, axis, x_axis: str, y_axis: str):
        """Нарисовать лучи (LineCollection) и маркеры driver'ов на ``axis``."""
        cut_index = self.plot_options['cut_index']
        segs = []
        segs_colors = []
        driver2_list = []
        driver4_list = []
        for series in self.get_good_traj():
            curve, driver2_points, driver4_points = self.divider(
                series['traj'].iloc[:cut_index], x_axis, y_axis
            )
            segs.append(curve)
            driver2_list.append(driver2_points)
            driver4_list.append(driver4_points)
            segs_colors.append(self.theta_color(series['theta']))

        col = collections.LineCollection(segs, colors=segs_colors, alpha=0.5, linewidth=0.5)
        axis.add_collection(col, autolim=True)

        if self.plot_options['show_marker']:
            for dr2, dr4, clr in zip(driver2_list, driver4_list, segs_colors):
                stars, tri = self.create_markers(dr2, dr4, clr, axis.transData)
                axis.add_collection(stars, autolim=True)
                axis.add_collection(tri, autolim=True)

    def draw_graphics(self, axis, save_lim= False):
        '''рисавание графиков значений вдоль луча'''
        bottom, top = axis.get_ylim()
        left, right = axis.get_xlim()  
        axis.clear()
        x_axis = self.plot_options['x_axis']
        y_axis = self.plot_options['y_axis']
        axis.set_ylabel(y_axis, fontsize=10)
        axis.set_xlabel(x_axis, fontsize=10)
        self._draw_ray_collection(axis, x_axis, y_axis)

        if save_lim:
            axis.set_ylim(bottom, top)
            axis.set_xlim(left, right)                      
        else: 
            axis.autoscale_view()                           

    def check_theta_lim(self, theta):
        return (self.min_theta <= theta) and (theta <= self.max_theta)
    
    def check_spectrum_lim(self, index):
        return (self.min_spectrum_index <= index) and (index <= self.max_spectrum_index)

    def theta_color(self, theta):
        if self.traj_model.max_theta>self.traj_model.min_theta:
            t = (theta-self.traj_model.min_theta)/(self.traj_model.max_theta-self.traj_model.min_theta)
            return self.colormaps(t)
        else:
            return mpl.colors.to_rgba('#0000F0',0.1)

    
    def get_good_traj(self):
        return ( series for series in self.traj_model.traj_series 
                if self.check_theta_lim(series['theta'])
                if self.check_spectrum_lim(series['index'])   
                if series['traj'] is not None )
    
    def create_markers(self, dr2, dr4, clr, offset_transform):
        stars = collections.RegularPolyCollection(
                                            numsides=5, # a pentagon
                                            sizes=(5,),
                                            facecolors= (clr,),
                                            edgecolors= (clr,),
                                            linewidths= (1,),
                                            offsets= dr2,
                                            offset_transform=offset_transform,
                                            )

        tri = collections.RegularPolyCollection(
                                            numsides=3, # a triangle
                                            sizes=(15,),
                                            facecolors= (clr,),
                                            edgecolors= (clr,),
                                            linewidths= (1,),
                                            offsets= dr4,
                                            offset_transform=offset_transform,
                                            )   
        return stars, tri
    
    def make_color_seg(self, ray: pd.DataFrame):
        points = np.array([ray['R'], ray['Z']]).T.reshape(-1, 1, 2)
        segments = np.concatenate([points[:-1], points[1:]], axis=1)
        #colors = (0.0, 0.0, 1.0, ray['power_density']/30)
        cut_index = self.plot_options['cut_index']
        rgba = list(zip(np.zeros(cut_index), np.zeros(cut_index), np.ones(cut_index), ray['power_density']/25))
        #rgba = list(zip(np.zeros(cut_index), np.zeros(cut_index), np.ones(cut_index), np.ones(cut_index)))
        return segments, rgba

    def make_color_seg_P_tot(self, ray: pd.DataFrame):
        points = np.array([ray['R'], ray['Z']]).T.reshape(-1, 1, 2)
        segments = np.concatenate([points[:-1], points[1:]], axis=1)
        #colors = (0.0, 0.0, 1.0, ray['power_density']/30)
        
        p_tot = np.array(ray['P_tot'])
        cut_index = len(p_tot) #self.plot_options['cut_index']
        one  = np.ones(cut_index)
        zero = np.zeros(cut_index)
        #b = one - np.array(p_tot)
        #a = np.full(cut_index, 0.2)
        b = one
        a = (one - np.array(p_tot))/20

        rgba = list(zip(zero, zero, b, a))
        #rgba = list(zip(np.zeros(cut_index), np.zeros(cut_index), np.ones(cut_index), np.ones(cut_index)))
        return segments, rgba

    def draw_poloidal_view(self, axis, save_lim= False):
        if self.show_power_density: 
            self.draw_power_density(axis)
        else:
            self.draw_trajectory(axis, save_lim)

    def _draw_power_density(self, axis, color_seg_fn):
        axis.clear()
        axis.plot(self.plasma_bound['R'], self.plasma_bound['Z'])
        cut_index = self.plot_options['cut_index']

        for series in self.get_good_traj():
            segments, colors = color_seg_fn(series['traj'].iloc[:cut_index])
            col = collections.LineCollection(segments, colors=colors, linewidth=0.5)
            axis.add_collection(col, autolim=True)

        if self.plot_options['show_grid']:
            axis.grid(visible= True)

        if self.plot_options['show_axis_labels']:
            axis.set_xlabel('R [m]')
            axis.set_ylabel('Z [m]')

        axis.autoscale_view()

    def draw_power_density(self, axis):
        self._draw_power_density(axis, self.make_color_seg)

    def draw_power_density2(self, axis):
        self._draw_power_density(axis, self.make_color_seg_P_tot)

    def draw_trajectory(self, axis, save_lim= False):
        bottom, top = axis.get_ylim()
        left, right = axis.get_xlim()

        axis.clear()
        axis.plot(self.plasma_bound['R'], self.plasma_bound['Z'])
        self._draw_ray_collection(axis, 'R', 'Z')

        if self.plot_options['show_grid']:
            axis.grid(visible= True)

        if self.plot_options['show_axis_labels']:
            axis.set_xlabel('R [m]')
            axis.set_ylabel('Z [m]')

        if save_lim:
            axis.set_ylim(bottom, top)
            axis.set_xlim(left, right)
        else:
            axis.autoscale_view()

    def update(self):
        self.time_stamp = self.traj_model.time_stamp
        self.draw_all(save_lim= True)
        self.canvas.draw()


    def destroy(self):
        if self.fig:
            plt.close(self.fig)
        super().destroy()   