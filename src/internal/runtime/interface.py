# User Interface

import ttkbootstrap as ttk
import ttkbootstrap.dialogs as dialogs
import ttkbootstrap.widgets as widgets
from ttkbootstrap.constants import *
from tkinter import filedialog
import os

class UiHeader:
    def __init__(self, master: ttk.Window, title: str, pad: int, description: str):
        self.frame = ttk.Frame(master)
        self.frame.grid(sticky="w", row=1)

        self.label_title = ttk.Label(self.frame, text=title, font={"family": "Helvetica", "weight": "bold", "size": 17}, anchor="w")
        self.label_title.grid(padx=(pad, 50), pady=(pad, 0), sticky="w")

        if description:
            self.label_description = ttk.Label(self.frame, text=description, anchor="w")
            self.label_description.grid(padx=pad, pady=(0, pad), sticky="w")

class PathBox:
    def __init__(self, master: str, label: str, stringvar: ttk.StringVar, padding: int, help_text: str = None):
        # Properties
        self._str_var = stringvar
        self._help_text = help_text

        # Ui
        self.frame = ttk.Frame(master)
        self.frame.grid(sticky="w")

        self.label = ttk.Label(self.frame, text=label, anchor="w")
        self.label.grid(row=0, column=0, padx=padding, pady=padding, sticky="w")

        self.entry = ttk.Entry(self.frame, textvariable=stringvar, width=50)
        self.entry.grid(row=0, column=1, padx=(0, padding), sticky="w")

        self.button_browse = ttk.Button(self.frame, text="Browse", bootstyle="secondary", command=self.browse)
        self.button_browse.grid(row=0, column=2, padx=(0, padding), sticky="w")

        self.button_find = ttk.Button(self.frame, text='Find Instance', bootstyle='secondary').grid(row=0, column=3, padx=(0, padding), sticky='w')

        if help_text:
            self.button_help = ttk.Button(self.frame, text="?", bootstyle="secondary", command=self.help)
            self.button_help.grid(row=0, column=4, padx=(0, padding), sticky="w")
    
    def help(self):
        dialogs.Messagebox.show_info(
            self._help_text,
            "Information"
        )
    
    def browse(self):
        start_dir: str = self._str_var.get() or None
        selection: str = filedialog.askdirectory(initialdir=start_dir)

        if os.path.exists(selection):
            self._str_var.set(selection)
        
        # print(f"{selection=}")

class Interface:
    def __init__(self, window_title: str):
        # Properties
        self.menus: dict[str, ttk.Menu] = {}

        # Initialise Tk
        self.root = ttk.Window(title=window_title, themename="darkly")
        self.root.resizable(False, False)
