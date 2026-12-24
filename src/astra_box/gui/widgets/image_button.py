import tkinter as tk
import tkinter.ttk as ttk

from astra_box.appdata import paths

IMAGE_DIR = paths.images_dir()
 
def create(parent, image_file, action):
    #print(IMAGE_DIR)
    img = tk.PhotoImage(file=IMAGE_DIR/image_file)
    btn = ttk.Button(parent, image=img, command=action)
    btn.image = img
    return btn
