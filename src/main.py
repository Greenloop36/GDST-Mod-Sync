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


def main():
    print("Running!")
    instance = app.App(__file__)
    instance.ui.root.update()

    if 'updated' in sys.argv:
        dialogs.Messagebox.show_info(f"Software update complete.\nYou are now running version {instance.project_version} of {instance.project['project_information']['name']}.", "Software Update")

    instance.ui.root.mainloop()
    instance.quit(instance.exit_code, instance.exit_code == -1)

    return instance.exit_code

# Runtime
if __name__ == "__main__":
    while True:
        exit_code: int = main()
        print(exit_code)

        if exit_code == 0:
            break
        elif exit_code == -1:
            continue
        else:
            break