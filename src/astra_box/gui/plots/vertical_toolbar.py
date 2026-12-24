import tkinter as tk

from matplotlib.backends.backend_tkagg import NavigationToolbar2Tk

class VerticalNavigationToolbar2Tk(NavigationToolbar2Tk):
   def __init__(self, canvas, window):
      super().__init__(canvas, window, pack_toolbar=False)
      # matplotlib >= 3.11 фиксирует высоту горизонтального тулбара
      # (height=50 + pack_propagate(False)); для вертикального это обрезает
      # кнопки, поэтому возвращаем авто-размер по содержимому.
      self.pack_propagate(True)

   # override _Button() to re-pack the toolbar button in vertical direction
   def _Button(self, text, image_file, toggle, command):
      b = super()._Button(text, image_file, toggle, command)
      b.pack(side=tk.TOP) # re-pack button in vertical direction
      return b

   # override _Spacer() to create vertical separator
   def _Spacer(self):
      s = tk.Frame(self, width=26, relief=tk.RIDGE, bg="DarkGray", padx=2)
      s.pack(side=tk.TOP, pady=5) # pack in vertical direction
      return s

   # disable showing mouse position in toolbar
   def set_message(self, s):
      pass


class CrosshairToolbar(VerticalNavigationToolbar2Tk):
    """Вертикальный тулбар с хуком ``on_cross(x, y)`` при движении мыши."""

    def __init__(self, canvas, window):
        super().__init__(canvas, window)
        self.on_cross = None

    def mouse_move(self, event):
        if event.button is None:
            return
        if event.inaxes and event.inaxes.get_navigate():
            try:
                s = event.inaxes.format_coord(event.xdata, event.ydata)
                if self.on_cross:
                    self.on_cross(event.xdata, event.ydata)
                self.set_message(s)
            except (ValueError, OverflowError):
                pass
        else:
            self.set_message(self.mode)