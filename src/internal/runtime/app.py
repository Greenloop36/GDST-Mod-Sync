# Application Class

from ..lib import file_system, project_types
from ..runtime import ui, updater

from .interface import *

import requests
import subprocess
import sys

from .synchroniser import Synchroniser
from .instance_finder import InstanceFinder

class App:
    def __init__(self, cwd: str):
        # Project Properties
        self.exit_code: int = 0

        ## Project Data
        self.FileSystem = file_system.FileSystem(cwd)
        self.config: dict = self.FileSystem.read_resource("internal/data/config.yaml", "yaml")
        self.project: project_types.Project = self.FileSystem.read_resource("internal/data/project.yaml", "yaml")
        self.project_version: str = self.project['repository']['distribution']['current_version']
        self.default_settings: dict[str, any] = self.FileSystem.read_resource("internal/data/default_settings.json", "json")

        self.ui = Interface(self.project["project_information"]["name"])
        self.settings = file_system.SettingsHelper(self.project["project_information"]["app_id"], self.default_settings)
        self.updater = updater.Updater(self.project["repository"]["owner"], self.project["repository"]["name"], os.path.dirname(__file__), ui_master=self.ui.root)

        # UI App

        ## Variables
        self.var_destination = ttk.StringVar()
        
        ## Menubar
        self.menubar = ttk.Menu(self.ui.root)
        self.ui.root.config(menu=self.menubar)

        ## File
        self.menu_file = ttk.Menu(self.menubar)
        self.menu_file.add_command(label="Software Update", command=self.software_update)
        self.menu_file.add_command(label="Reset mod definitions", command=self.reset_mod_defs)
        self.menu_file.add_command(label="Reset user settings", command=self.reset_settings)
        self.menu_file.add_separator()
        self.menu_file.add_command(label=f"Information...", command=self.information)
        self.menu_file.add_command(label="Reload", command=self.restart)
        self.menu_file.add_command(label="Quit", command=self.quit)

        self.menubar.add_cascade(label="File", menu=self.menu_file)

        ## File
        self.menu_view = ttk.Menu(self.menubar)
        self.console_reveal = ttk.BooleanVar()
        self.console_reveal.set(False)
        self.menu_view.add_checkbutton(label="Reveal Console", command=self.reveal_console, onvalue=1, offvalue=0, variable=self.console_reveal)

        self.menubar.add_cascade(label="View", menu=self.menu_view)


        # self.ui.create_menu("File")
        # self.ui.create_menubutton("File", "Perform software update", self.software_update)

        ## Header
        self.app_header = UiHeader(self.ui.root, self.project["project_information"]["name"], 15, "Automatically sync active mods on the Purple Concrete Powder Craft Minecraft server")

        ## Content
        self.app_content = ttk.Frame(self.ui.root)
        self.app_content.grid()

        self.entry_destination = PathBox(self.ui.root, "Mods Directory", self.var_destination, 15,
            "This is your mods folder. To get this file:\n"
            "- Open CurseForge and select your profile\n"
            "- Click the three dots next to the Play button\n"
            "- Click the \"Open Folder\" button from the list\n"
            "- Open the \"mods\" folder, and then copy the path\n"
            "- Paste the copied path into the text box to the left.\n\n"
            "You will only have to do this once! Your settings are saved automatically."
            )

        ## Buttons
        self.frame_buttons = ttk.Frame(self.ui.root)
        self.frame_buttons.grid(sticky="nsew")
        self.frame_buttons.columnconfigure(1, weight=1)

        ### button: Quit
        self.button_quit = ttk.Button(self.frame_buttons, text="Quit", bootstyle="secondary", command=self.quit)
        self.button_quit.grid(sticky="w", padx=15)

        ## Main Buttons
        self.container_main_buttons = ttk.Frame(self.frame_buttons)
        self.container_main_buttons.grid(row=0, column=1, sticky="e", pady=15)

        ### button: Refresh
        # self.button_Refresh = ttk.Button(self.container_main_buttons, text="Verify local files", bootstyle="secondary", command=self.refresh)
        # self.button_Refresh.grid(sticky="e")

        ### button: Sync
        self.button_sync = ttk.Button(self.container_main_buttons, text="Start Analysis", bootstyle="primary", command=self.sync)
        self.button_sync.grid(sticky="e", padx=15, row=0, column=1)

        ### button: Find Instance
        self.entry_destination.button_find.configure(command=self.find_instance)

        self.ui.root.update()

        # Check for updates
        # can_update: bool = self.check_for_updates()
        # if 'NO_UPDATE_CHECK' in os.environ and not os.environ['NO_UPDATE_CHECK']:
        self.check_for_updates()

        # if can_update:
        #     try:
        #         Banner(self.ui.root, f"A software update is available.")
        #     except Exception as e:
        #         print(e)

        # Apply settings
        self.var_destination.set(self.settings.get_setting("destination_dir"))

        if self.var_destination.get() == "":
            self.onboarding()

    def onboarding(self):
        version: str = self.project["repository"]["distribution"]["current_version"]
        name: str = self.project["project_information"]["name"]

        if dialogs.Messagebox.yesno(
            message=(
                f"Welcome to version {version} of {name}!\n\n"
                "This software will sync (add, remove, and update) all active server mods to a directory of your choice.\n"
                "You currently don't have a mods folder set. Do you want to use the instance finder wizard to quickly set-up your mods folder?"
                # "Please note: This version is only compatible with mods for NeoForge."
            )
        ) == 'Yes':
            self.find_instance()

    def find_instance(self):
        def on_confirm(_, instance):
            dir: str = InstanceFinder.get_mod_dir(instance)
            self.settings.set_setting("destination_dir", dir)
            # self.entry_destination._str_var.set(dir)
            self.var_destination.set(dir)

            dialogs.Messagebox.show_info("Directory updated.")
            return 0

        InstanceFinder.main_logic(on_confirm, self.ui.root)

    def reset_settings(self):
        if dialogs.Messagebox.yesno(
            message=(
                'Are you sure that you want to reset your settings? This action is irreversible!\n'
                'The software will restart if you choose to reset.'
            )
        ) == 'Yes':
            self.settings.set_setting("destination_dir", '')
            dialogs.Messagebox.show_info("Settings reset.\nThe software will now restart.")
            # sys.exit(0)
            self.restart(True)

    def reset_mod_defs(self):
        try:
            destination: str = self.var_destination.get() or ""
            if not os.path.exists(destination):
                dialogs.Messagebox.show_error("No such file exists", "Error", alert=True)
                return
    
            repository_name: str = self.config['sync_location']
            Synchroniser(destination, repository_name).write_defs_file({})
        except Exception:
            return dialogs.Messagebox.show_error("Failed to delete the file. Please delete the file (mods.json) from your mods folder manually.")
        else:
            return dialogs.Messagebox.show_info("Mod definitions were reset successfully.")
    # 
    def check_for_updates(self) -> bool:
        # return True
        update_available, newest_version = self.updater.is_update_available(self.project_version)
        if update_available:
            dialogs.Messagebox.show_info(
                f"A new version, {newest_version}, is available.\nTo install it, click on File > Software Update.",
                "Software Update"
            )

            self.software_update()

        return update_available

    def reveal_console(self):
        reveal: bool = self.console_reveal.get()

        self.console_reveal.set(reveal)
        ui.raise_console(reveal)


    def update_config(self):
        # Update saved dest dir
        destination: str = self.var_destination.get() or ""

        if os.path.exists(destination):
            self.settings.set_setting("destination_dir", destination)
    

    # UI Interaction
    def sync(self):
        destination: str = self.var_destination.get() or ""

        if not os.path.exists(destination):
            print("bad dir", destination)
            dialogs.Messagebox.show_error("Cannot sync: invalid destination directory", "Error", alert=True)
            return

        if '.minecraft' in destination:
            if dialogs.Messagebox.yesno(
                message=(
                    "WARNING: You are using the vanilla Minecraft launcher, which this software is not intended to be used with.\n"
                    "This may result in unexpected behaviour. If you have not synced before, please move all of your current mods into a different folder before continuing\n\n"
                    "We recommend using \"Prism Launcher\", as it is easy to setup, use, and is compatible with this software. "
                    "The developer of this software is not responsible for any adverse affects caused by syncing to the vanilla Minecraft folder.\n\n"
                    "Do you wish to continue?"
                )
            ) != "Yes": return
                

        repository_name: str = self.config['sync_location']

        Synchroniser(destination, repository_name).main_logic()

    def refresh(self):
        # Variables
        directory: str = self.var_destination.get() or ""
        
        server_files: list[str] = []
        local_files: list[str]  = []

        problems: list[str] = []

        # Verify
        if not os.path.exists(directory):
            return dialogs.Messagebox.show_warning(
                f"You must set a destination directory.",
                "Warning"
            )
        
        if os.path.basename(directory) != "mods":
            choice: str = dialogs.Messagebox.yesno(f"Are you sure that this is your mods folder?", "Warning", alert=True)
            if choice != "Yes": return
        
        # Get
        try:
            response = requests.get(f"https://api.github.com/repos/{self.config["sync_location"]}/contents/")
        except Exception as e:
            return dialogs.Messagebox.show_error(
                f"Refresh failed!\n{type(e).__name__}: {e}",
                "Error"
            )

        # print(f"https://api.github.com/repos/{self.config["sync_location"]}/contents/")
        
        # Parse response
        for data in response.json():
            file_name: str = data["name"]
            # file_hash: str = data["sha"]

            # server_files[file_name] = file_hash
            server_files.append(file_name)

        # Parse local files
        # print(directory)
        for name in os.listdir(directory):
            # print("a", name)
            if name.startswith("."): continue
            # if not os.path.isfile(name): continue
            
            local_files.append(name)
            

        # Find problems
        for name in server_files:
            if name not in local_files:
                problems.append(f'Missing file "{name}"!')
                # print("bad",name)
                continue

            # if local_files[name] != hash:
            #     print(f"{local_files[name]}\n{hash}\n")
            #     problems.append(f'Local file "{name}" mismatch between server!')
        
        # Report problems
        if len(problems) == 0:
            return dialogs.Messagebox.show_info(
                "No problems found!",
                "Information"
            )
        else:
            result: str = ""

            for i in problems:
                result += f"- {i}\n"
            
            result += "\nPlease synchronise your files."

            return dialogs.Messagebox.show_warning(result, "Problems detected")

    def quit(self, exit_code: int = 0, skip_save: bool = False):
        if not skip_save:
            self.update_config()
        
        self.exit_code: int = exit_code

        try: self.ui.root.destroy()
        except: pass

    def restart(self, skip_save: bool = False):
        self.quit(-1, skip_save)
    
    def software_update(self):
        update_available, new_version = self.updater.is_update_available(self.project_version)

        if not update_available:
            choice: str = dialogs.Messagebox.yesno("You are already running the latest version.\nRedownload this current version?", "Software Update", alert=True)

            if choice == "No":
                return
        
        # Updater does not support updating as .exe
        # if file_system.is_running_as_exe():
        #     # choice: str = dialogs.Messagebox.yesno("Cannot update as an .exe file.\nOpen the releases page to download manually?", "Software Update", alert=True)



        #     if choice == "Yes":
        #         url: str = f"https://github.com/{self.project["repository"]["owner"]}/{self.project["repository"]["name"]}/releases/latest"
        #         # print(url)
        #         webbrowser.open(url)

        #     return

        
        choice: str = dialogs.Messagebox.okcancel("Perform a software update?", "Software Update")

        if choice == "OK":
            if file_system.is_running_as_exe():
                ## Update .exe file
                try:
                    latest_project_file = self.updater.get_latest_project_information()
                except Exception as e:
                    return dialogs.Messagebox.show_error("Failed to get the latest project information.", "Error")

                installer_path: str = os.path.join(os.path.dirname(sys.executable), "installer.exe")

                update_success, update_result = self.updater.update_binary(
                    latest_project_file['repository']['distribution']['binaries']['updater'],
                    latest_project_file['repository']['distribution']['current_version'],
                    installer_path,
                    self.ui.root
                )

                if update_success:
                    subprocess.Popen([installer_path, '/SP-', '/silent', '/noicons', '/nocancel', '/RESTARTAPPLICATIONS'])
                    self.quit()
                    return
                else:
                    return dialogs.Messagebox.show_error(f"Update failed: {update_result}\n\nPlease try again, or download the update manually if this issue persists.", "Software Update")
            else:
                return dialogs.Messagebox.show_error(f"Please re-build from the Repository.", "Software Update")
    
    def information(self):
        dialogs.Messagebox.show_info(
            f"You are currently running version {self.project_version} of {self.project["project_information"]["name"]}.\n\n"
            f"This project is licensed under the GPL-3.0 license.\nFor more information, view the LICENSE file."
            ,
            "Information"
        )