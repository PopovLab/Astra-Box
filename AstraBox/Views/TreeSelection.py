"""Помощники сохранения выделения в ``ttk.Treeview`` при перерисовке.

Нужны, чтобы ``refresh_folder`` не сбрасывал выбранную строку в
``ListView``/``TableView`` (фаза 4, Q7).
"""

import tkinter as tk


def selected_text(tree: tk.ttk.Treeview) -> str | None:
    """Возвращает ``text`` текущей выделенной строки (или ``None``)."""
    selection = tree.selection()
    if not selection:
        return None
    try:
        return tree.item(selection[0])["text"]
    except Exception:
        return None


def restore_selection(
    tree: tk.ttk.Treeview, iid: str, name: str, selected_name: str | None
) -> None:
    """Восстанавливает выделение строки с именем ``name``."""
    if selected_name is not None and name == selected_name:
        tree.selection_set(iid)
        tree.see(iid)
