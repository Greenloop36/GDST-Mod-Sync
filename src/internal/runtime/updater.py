"""

    Software Updater
    @gl36

    2026-12-08
"""

## Imports
import tkinter as tk
from tkinter import ttk
import ttkbootstrap

from time import time

import logging
import traceback

import requests
import sys
import os
import threading
import concurrent.futures

import zipfile
import tempfile
import shutil
import io
import yaml

from .user_interface.progress_window import ProgressWindow, Bar

## Types
type Result = tuple[bool, str | None]

## Class
def format_error(exception: Exception, message: str = None) -> str:
    name: str = type(exception).__name__

    if message:
        message = f'{message} '
    else:
        message = ""

    logging.error(f'{name}: {exception}\n{traceback.format_exc()}')
    return f'{message}[{name}]: {str(exception)}'

class UpdaterInterface:
    def __init__(self, title: str, update_name: str, ui_master: tk.Tk | None = None) -> None:
        # Properties
        self.ui_master = ui_master
        self.title = title
        self.update_name = update_name

        self._loop: threading.Thread = None
        self._running: bool = False
        self._text_status: str = ""
        self._progress_current: float | int = 0
        self._progress_max: float | int = 0

        # Init
        if not self.ui_master:
            self.root = tk.Tk()
        else:
            self.root = tk.Toplevel(self.ui_master)

        self.root.title(title)
        self.root.resizable(False, False)
        self.root.attributes("-topmost", True)
        self.root.focus()
        # self.root.attributes(toolwindow=1)

        # self.root.transient(1)
        
        # Create UI
        self.container = ttk.Frame(self.root, padding=20)
        self.container.grid()

        self.label_title = ttk.Label(self.container, text=self.update_name, anchor="w")
        self.label_title.pack(expand=True, fill="x")

        self.label_status = ttk.Label(self.container, text="preparing...", anchor="w")
        self.label_status.pack(expand=True, fill="x")

        self.progress_bar = ttkbootstrap.Progressbar(self.container, length=350, bootstyle="info striped")
        self.progress_bar.pack(fill="x", expand=True, pady=(20, 0))
    
    def set_status(self, text: str = ""):
        self._text_status = text
    
    def set_progress(self, current: float | int = None, max: float| int = None):
        if current == -1:
            self.progress_bar.configure(mode="indeterminate")
            self.progress_bar.start(10)
        else:
            try:
                self.progress_bar.stop()
                self.progress_bar.configure(mode="determinate")
            except Exception: pass

            if current != None:
                self._progress_current = current
            
            if max != None:
                self._progress_max = max
    
    def poll(self):
        self.label_status.config(text=self._text_status)
        self.progress_bar["value"] = self._progress_current
        self.progress_bar.config(maximum=self._progress_max)

        self.root.update()
    
    # def _runloop(self):
    #     while self._running:
    #         self.poll()

    # def loop_start(self):
    #     self._loop = threading.Thread(target=self._runloop)
    #     self._running = True
    #     self._loop.start()
    
    # def loop_stop(self):
    #     self._running = False
    #     self._loop.join()
    
    def destroy(self):
        try:
            self.root.destroy()
        except Exception: pass
            

class Updater:
    def __init__(self,
            author: str,
            repository: str,
            directory: str,
            update_title: str = "Software Update",
            update_name: str = "performing software update...",
            ui_master: tk.Tk = None
        ) -> None:
        
        self.author = author
        self.repository = repository
        self.dir = directory
        self.ui_master = ui_master
        self.title = update_title
        self.update_name = update_name

        self.interface: UpdaterInterface = None
        self._update_result: Result = None
    
    def update(self) -> Result:
        # Init UI
        self.interface = UpdaterInterface(self.title, self.update_name, self.ui_master)

        # Run update
        update_thread = threading.Thread(target=self._update)
        update_thread.start()

        while update_thread.is_alive():
            self.interface.poll()
        
        try: update_thread.join()
        except: pass

        self.interface.destroy()
        return self._update_result or (False, "Unknown error")

    def _update(self) -> Result:
        # Set UI
        self.interface.set_progress(-1)

        # Download new archive
        self.interface.set_status("downloading archive")
        try:
            download_response = requests.get(f'https://api.github.com/repos/{self.author}/{self.repository}/zipball')
            download_response.raise_for_status()
        except Exception as e:
            self._update_result = (False, format_error(e, "Download failed!"))
            return
        
        self.interface.set_progress(1, 3)
        
        # Install the downloaded archive in a temporary file
        # try:
        #     installed_archive = tempfile.TemporaryFile(mode="wb", suffix=".zip")
        #     installed_archive.write(download_response.content)
        # except Exception as e:
        #     interface.destroy()
        #     return False, format_error(e, "Failed to install temporary archive!")
        
        # Extract the downloaded archive
        self.interface.set_status("extracting downloaded archive")
        try:
            # Create a temporary directory to extract to
            archive_dump = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)

            # Create a temporary buffer containing the zip data
            zip_buffer = io.BytesIO(download_response.content)
            
            # Extract the file
            with zipfile.ZipFile(zip_buffer, "r") as file:
                file.extractall(archive_dump.name)
            
            # The downloaded archive is no longer required, so remove it.
            # installed_archive.close()
            # del installed_archive
        except Exception as e:
            self._update_result = (False, format_error(e, "Failed to extract the downloaded archive!"))
            return
        
        self.interface.set_progress(2)
        
        # Remove the current files
        # interface.set_status("removing current installation")
        # try:
        #     shutil.rmtree(self.dir)
        #     os.makedirs(self.dir)
        # except Exception as e:
        #     
        #     return False, format_error(e, "Failed to remove the current installation!")
        
        # interface.set_progress(3)

        # Install the extracted data
        self.interface.set_status("installing update")
        try:
            for folder in os.listdir(archive_dump.name):
                shutil.copytree(f'{archive_dump.name}\\{folder}', self.dir, dirs_exist_ok=True)
        except Exception as e:
            self._update_result = (False, format_error(e, "Failed to install new files!"))
            return
        
        self.interface.set_progress(3)
        
        # Finish the update
        self.interface.set_status("finishing update")
        archive_dump.cleanup()
        self._update_result = (True, None)

        self.interface.destroy()

        return True, None
    
    def get_repository_file_content(self, path: str, initial_dir: str = "src/") -> Result:
        try:
            response = requests.get(f'https://raw.githubusercontent.com/{self.author}/{self.repository}/refs/heads/main/{initial_dir}{path}')
            response.raise_for_status()
        except Exception as e:
            return False, format_error(e, f'Failed to get file {path}! ')
        else:
            return True, response.text

    def get_latest_project_information(self) -> dict:
            success, result = self.get_repository_file_content("internal/data/project.yaml")

            if not success:
                raise Exception(result)
    
            return yaml.safe_load(result)
        
    def is_update_available(self, current_version: str) -> Result:
        try:
            project_file: dict = self.get_latest_project_information()
        except Exception:
            return False, current_version

        latest_version: str = project_file['repository']['distribution']['current_version']

        if latest_version == current_version:
            # 
            return False, latest_version
        else:
            # An update is available
            return True, latest_version

    def update_binary(self, binary_name: str, version: str, application_path: str, Tk: tk) -> Result:
        pw = ProgressWindow(description="Software Update")
        bar_main = pw.add_bar(Bar(
            label='Preparing software update...',
            order=1,
            id='main',
            mode='indeterminate'
        ))

        def update():
            nonlocal binary_name
            nonlocal version
            nonlocal application_path
            nonlocal Tk, pw, bar_main

            try:
                retrieve_binary = requests.get(
                    f'https://github.com/{self.author}/{self.repository}/releases/download/{version}/{binary_name}',
                    stream=True
                )

                retrieve_binary.raise_for_status()

                total_size: int = int(retrieve_binary.headers.get('content-length'), 0)
                block_size: int = 1024
                progress: int = 0
                last_update: float = 0

                bar_main.update_label("Downloading software update package...")
                bar_main.update_progress(progress=0, max=1)

                with open(application_path, "wb") as file:
                    for data in retrieve_binary.iter_content(block_size):
                        file.write(data)
                        progress += len(data)

                        if (time() - last_update) > .1:
                            bar_main.update_progress(progress=progress / total_size)
                            last_update = time()
            except requests.HTTPError as e:
                return False, f'HTTP {retrieve_binary.status_code}: {retrieve_binary.reason}'
            except PermissionError:
                return False, 'Failed to write to file.'
            except OSError as e:
                return False, f'OSError: {e}'
            else:
                if total_size != progress:
                    return False, "Failed to download file."
                else:
                    return True, ""
        
        with concurrent.futures.ThreadPoolExecutor() as executor:
            future = executor.submit(update)
            while future.running():
                pw.root.update()

            pw.root.destroy()
            return future.result()



