# Sync UI
# 24/12/2026

import ttkbootstrap as ttk
from ttkbootstrap.dialogs import Messagebox as dialogs
import ttkbootstrap.widgets as widgets
from ttkbootstrap.constants import *
from collections.abc import Callable
import time


from .progress_window import ProgressWindow
from ..common.finder_types import *

class InstanceConfirmButton:
    def __init__(self, parent: ttk.Frame):
        self.button = ttk.Button(
            master=parent,
            text='',
            bootstyle='primary',
        ).pack(
            side='right'
        )

        self.set_state()

    def set_state(self, instance_name: str | None = None):
        if instance_name:
            self.button.configure(
                text=f'Use instance "{instance_name}"'
            )

            self.button.state(['!disabled'])
        else:
            self.button.configure(
                text='Select an instance...'
            )
            self.button.state(['disabled'])

class ControlButtons:
    def __init__(self, root: ttk.Toplevel):
        self.root = root

        self.container = ttk.Frame(self.root)
        self.container.pack(fill='x')

        self.button_start = InstanceConfirmButton(self.container)

class FinderTopLevel:
    def __init__(self, master: ttk.Window):
        self.root = ttk.Toplevel('Instance Finder', transient=master)
        self.root.grab_set()
        self.selected_instance: Instance = None

        self.columns = [
                '#', # List index + 1 of the instance
                {'text': 'Instance Name', 'anchor': 'w'}, # Friendly name of the instance
                {'text': 'Version', 'stretch': True}, # Version of the instance, ie "NeoForge (21.1.267)", "1.19.2 (forge-43.3.5)"
                {'text': 'Last Played', 'anchor': 'e'} # YYYY-MM-DD HH:MM:SSS date of when the instance was last played, or 'Never'
            ]

        self.container = ttk.Frame(self.root, padding=15).pack(expand=True, fill='both')

        # Select callback
        def selected(tablerows: list[ttk.TableRow]):
            nonlocal self

            rows: list[list[str]] = []

            for r in tablerows:
                rows.append(r.values)

            if len(rows) == 1:
                index: int = int(rows[0][0]) - 1
                self.on_select(self.instances[index])
                # result = on_select(self, self.instances[index])

                # if result == 0:
                #     self.root.destroy()
            else:
                self.info_table.selection_clear()
                dialogs.show_warning('Please select only one instance.')
                self.root.grab_set()
                self.buttons.button_start.set_state()

        # UI
        self.header_label = ttk.Label(
            self.container,
            text="List of available instances. Click to select.\nBy default, this list is sorted with the last played instance at the top."
            ).pack(fill='x')

        self.info_table = widgets.Tableview(
            self.container,
            coldata=self.columns,
            rowdata=[],
            disable_right_click=True,
            yscrollbar=True,
            searchable=True,
            paginated=False,
            bootstyle=PRIMARY,
            autofit=True,
            on_select=selected
        )

        self.info_table.pack(fill='both', expand=True, pady=15, side='top')
        self.buttons = ControlButtons(self.container)

    def on_select(self, instance: Instance):
        self.selected_instance = instance
        self.buttons.button_start.set_state(instance.name)

    def bind_to_confirm(self, method: Callable[[FinderTopLevel, Instance], int]):
        def run():
            nonlocal self, method

            result = method(self, self.selected_instance)
            
            if result == 0:
                self.root.destroy()

        self.buttons.button_start.button.configure(command=run)

    def set_table(self, instances: list[Instance]):
        self.instances: list[Instance] = instances
        rows: list[list] = []

        for index, instance in enumerate(instances):
            rows.append([
                index + 1,
                instance.name,
                instance.loader,
                instance.format_last_played()
            ])

        self.info_table.build_table_data(self.columns, rows)
        self.info_table.selection_clear()
        self.info_table.sort_column_data(cid=3, sort=1)


class ClientSelector:
    def __init__(self, clients: list[Client], master: ttk.Window):
        self.clients = clients

        self.root = ttk.Toplevel('Client Selector', transient=master)
        self.root.resizable(False, False)
        self.root.grab_set()
        self.root.focus()

        self.container = ttk.Frame(self.root, padding=15).pack(expand=True, fill='both')
        ttk.Label(self.container, text='Select which client you use to launch Minecraft.').pack(expand=True, side='top', fill='x', pady=(0, 15))
        ttk.Separator(self.container).pack(expand=True, fill='x', side='top', pady=(0, 15))

        self.client_selector = ttk.Frame(self.container).pack(fill='x', expand=True)
        self.client_variable = ttk.StringVar(self.client_selector)
        self.selected_client: Client = None

        for c in clients:
            ttk.Radiobutton(
                self.client_selector,
                text=c.friendly_name,
                variable=self.client_variable,
                command=self.on_select,
                value=c.name
            ).pack(
                fill='x',
                expand=True,
                pady=(0, 10)
            )
        
        ttk.Separator(self.container).pack(expand=True, fill='x', pady=(5, 15))

        self.actions_container = ttk.Frame(self.container).pack(side=BOTTOM, fill='x', expand=True)

        self.button_confirm = ttk.Button(
            self.actions_container,
            text='Continue',
            bootstyle='primary',
            command=self.on_confirm
        ).pack(side=RIGHT, padx=(15, 0))

        self.button_cancel = ttk.Button(
            self.actions_container,
            text='Cancel',
            bootstyle='secondary',
            command=self.on_cancel
        ).pack(side=RIGHT)

        self.button_confirm.state(['disabled'])

    def on_select(self):
        client_name = self.client_variable.get()
        client: Client = None

        for i in self.clients:
            if i.name == client_name:
                client = i
                break

        self.selected_client = client
        self.button_confirm.state(['!disabled'])
    
    def on_confirm(self):
        if not self.selected_client:
            return dialogs.show_error("Please select a client.")

        print('confirmed:', self.selected_client.friendly_name)
        self.root.destroy()

    def on_cancel(self):
        self.selected_client = None
        self.root.destroy()

    @staticmethod
    def show_dialog(clients: list[Client], master: ttk.Window) -> Client | None:
        window = ClientSelector(clients, master)
        # window.root.mainloop()
        window.root.wait_window(window.root)

        return window.selected_client        

if __name__ == "__main__":
    f = FinderTopLevel()
    f.set_table([
        Instance("", "pcp-craft", int(time.time() / 1000), "NeoForge (21.1.267)")
    ])

    def a(self, instance: Instance):
        print(instance.name)

    f.bind_to_select(a)
    f.root.mainloop()