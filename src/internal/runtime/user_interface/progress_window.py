import ttkbootstrap as ttk
import ttkbootstrap.widgets as widgets
from ttkbootstrap.constants import *

class Bar:
    def __init__(self,
            label: str,
            order: int,
            id: str,
            progress: float = 0,
            max: float = 1,
            bootstyle: str = 'primary',
            mode: str = 'determinate'
            ):
        self.label = label
        self.order = order
        self.progress = progress
        self.max = max
        self.bootstyle = bootstyle
        self.mode = mode
        self.id = id

class ActiveBar:
    def __init__(self, bar: Bar, master: ttk.Frame):
        self.bar = bar
        self.master = master

        self.container = ttk.Frame(self.master, bootstyle='bordered').grid(row=bar.order, column=0, pady=(15, 0), sticky="w")

        self.label_widget = ttk.Label(
            self.container, text=bar.label
        ).pack(fill='x', side='top', expand=True)

        self.bar_widget = ttk.Progressbar(
            self.container,
            length=600,
            bootstyle=f'{bar.bootstyle} striped',
            mode=bar.mode,
            maximum=bar.max,
            value=bar.progress
        ).pack(fill='x', side='left', expand=True)

        if bar.mode == 'indeterminate':
            self.update_progress(bar.mode)

    def update_label(self, new_label: str):
        self.label_widget.configure(text=new_label)

    def update_progress(self, mode: str = 'determinate', progress: float = None, max: float = None):
        if mode == 'indeterminate':
            self.bar_widget.configure(mode='indeterminate', max=100)
            self.bar_widget.start()
        else:
            self.bar_widget.configure(mode='determinate')
            # self.update_progress(max=self.bar.max)
            try: self.bar_widget.stop()
            except: pass

            if progress != None:
                self.bar_widget['value'] = progress
            if max != None:
                self.bar_widget.configure(maximum=max)

class ProgressWindow:
    def __init__(
            self,
            bars: list[Bar] = [],
            description: str = None,
            window_title: str = "",
    ):
        self.bars = bars
        self.active_bars: dict[str, ActiveBar] = {}
        self.root = ttk.Toplevel(window_title, topmost=True)
        self.root.resizable(False, False)
        self.root.grab_set()

        if not description:
            description = window_title

        self.container = ttk.Frame(self.root, padding=15).pack(fill='both', expand=True)
        self.container.columnconfigure(0, weight=1)
        self.description_label = ttk.Label(
            self.container, text=description
            ).grid(row=0, column=0, sticky="w")

        for bar in self.bars:
            self.add_bar(bar)

    def add_bar(self, bar: Bar):
        active_bar = ActiveBar(bar, self.container)
        self.active_bars[bar.id] = active_bar

        return active_bar

    def get_bar(self, id: str):
        return self.active_bars[id]

    def remove_bar(self, id: str):
        self.active_bars[id].container.destroy()
        del self.active_bars[id]

    def destroy(self):
        self.root.grab_release()
        self.root.destroy()

if __name__ == "__main__":
    w = ProgressWindow(
        [
            Bar('Task one', 1, 't1', .25),
            Bar('Subtask', 2, 's1', bootstyle='secondary', mode='indeterminate')
        ],
        'Big task'
    )

    w.root.mainloop()