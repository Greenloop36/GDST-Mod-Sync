"""

    Application Root
    @gl36

    20/06/2025

"""

# Imports
import sys
sys.dont_write_bytecode = True
import ttkbootstrap.dialogs as dialogs
from ttkbootstrap.constants import *

import internal.runtime.app as app

def void() -> None:
    pass

# Project




# Runtime
if __name__ == "__main__":
    instance = app.App(__file__)
    instance.ui.root.update()

    if 'updated' in sys.argv:
        dialogs.Messagebox.show_info(f"Software update complete.\nYou are now running version {instance.project_version} of {instance.project['project_information']['name']}.", "Software Update")

    instance.ui.root.mainloop()
    instance.quit()