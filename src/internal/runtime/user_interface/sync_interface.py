# Sync UI
# 24/12/2026

import ttkbootstrap as ttk
import ttkbootstrap.dialogs as dialogs
import ttkbootstrap.widgets as widgets
from ttkbootstrap.constants import *

from .progress_window import ProgressWindow

from ..common.sync_types import SyncAction

# class ProgressInformation:
#     def __init__(self, root: ttk.Toplevel):
#         self.root = root

#         self.container = ttk.Frame(self.root, padding=(10, 10))
#         self.container.pack(fill='x', expand=True, padx=10, pady=10, side='bottom')

#         self.label = ttk.Label(self.container)
#         self.label.pack(fill='x', expand=True)

#         self.bar = ttk.Progressbar(self.container, bootstyle=PRIMARY)
#         self.bar.pack(fill='x', expand=True, pady=(10, 0))

#         # Testing
#         self.bar.configure(mode=INDETERMINATE)
#         self.bar.start(25)
#         self.label.configure(text="label albllbebeb")


class ControlButtons:
    def __init__(self, root: ttk.Toplevel):
        self.root = root

        self.container = ttk.Frame(self.root)
        self.container.pack(fill='x')

        self.button_start = ttk.Button(self.container, text="Sync Now", bootstyle='primary'
                                       ).pack(side='right')

class SyncTopLevel:
    def __init__(self):
        self.root = ttk.Toplevel('Synchroniser')
        self.root.grab_set()
        # self.root.geometry("1300x500")

        self.columns = [
                'Mod', # Friendly name of the mod
                {'text': 'Description', 'stretch': True}, # Description of changes, i.e "x will be installed", "x will be updated... etc"
                {'text': 'Action', 'anchor': 'e', 'width': 100} # Short name of action, i.e "Update", "Add"
            ]

        self.container = ttk.Frame(self.root, padding=15).pack(expand=True, fill='both')

        # UI
        self.header_label = ttk.Label(self.container, text="Summary of Actions").pack(fill='x')

        self.info_table = widgets.Tableview(
            self.container,
            coldata=self.columns,
            rowdata=[],
            disable_right_click=True,
            yscrollbar=True,
            searchable=False,
            paginated=False,
            bootstyle=PRIMARY
        )

        self.info_table.pack(fill='both', expand=True, pady=15, side='top')
        self.buttons = ControlButtons(self.container)

    def set_table(self, actions: list[SyncAction]):
        rows: list[list] = []

        for i in actions:
            description: str = None
            action_name: str = i.action
            match i.action:
                case 'add':
                    action_name = "install"
                    description = f"install version {i.mod.version}"
                case 'remove':
                    description = f"delete mod {i.mod.name}"
                case 'repair':
                    description = f"repair to version {i.mod.version}"
                case 'update':
                    description = f"update to version {i.mod.version}"

            rows.append([i.mod.name, description, action_name])

        self.info_table.build_table_data(self.columns, rows)


if __name__ == "__main__":
    # i = Interface("Test Window")
    SyncTopLevel(None).root.mainloop()