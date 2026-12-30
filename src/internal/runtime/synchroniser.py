# Mod Synchroniser
# 2026/12/17

# Import
import os
import requests
import tempfile
import zipfile
import concurrent.futures
import json
import tomllib
import hashlib
import time
import base64
import uuid
import traceback
import laptop_battery_status as lbs
from typing import Literal

from ttkbootstrap.dialogs import Messagebox as dialogs

# from .updater import UpdaterInterface as ProgressInterface
from .user_interface.progress_window import ProgressWindow, Bar, ActiveBar
from .user_interface.sync_interface import SyncTopLevel

from .common.sync_types import SyncAction, ModDefinition

# Constants
MODRINTH_REQUESTS_PER_MINUTE: int = 275 # Max 300
MOD_DEFS_FILE: str = "mod_sync.json"
CURSEFORGE_API_KEY: str = "$2a$10$bL4bIL5pUWqfcO7KQtnMReakwtfHbNKh6v1uTpKlzhwoueEJQnPnm" # https://cf.polymc.org/api

# Functions
def request_ratelimit() -> None:
    sleep_time: float = 1 / MODRINTH_REQUESTS_PER_MINUTE

    return time.sleep(sleep_time)

def exception_to_string(e: Exception) -> str:
    return f'({type(e).__name__}) {str(e)}'

def modrinth_api_call(url: str, params: list | dict, url_prefix: str = "https://api.modrinth.com/v2/", method: str = "GET") -> requests.Response:
    default_headers = {
        "User-Agent": "Greenloop36/GDST-Mod-Sync (ewanakira@gmail.com)"
    }

    request_ratelimit()

    print(f'Sending {method} to {url_prefix + url}')
    r: requests.Response = requests.request(
        method=method,
        url=url_prefix + url,
        params=params,
        headers=default_headers
    )

    if r.status_code != 200:
        try:
            response_json: dict = r.json()
            if 'error' in response_json and 'description' in response_json:
                raise Exception(f"Encountered {response_json['error']} error whilst accessing {url_prefix + url}: {response_json['description']}")
        except Exception: pass

    print(f'    HTTP {r.status_code} {r.reason}')

    return r

def modrinth_download(url: str, path: str, bar: ActiveBar | None = None):
    request_ratelimit()
    
    if bar:
        bar.update_progress(mode='indeterminate')

    download = requests.get(
        url=url,
        stream=True
    )
    download.raise_for_status()

    total_length: int = int(download.headers.get('content-length'), 0)
    block_size: int = 1024
    progress: int = 0
    last_update: float = 0

    if bar:
        bar.update_progress(progress=0, max=1)

    with open(path, "wb") as file:
        for data in download.iter_content(block_size):
            file.write(data)
            progress += len(data)

            if bar and (time.time() - last_update) >= .05:
                last_update = time.time()
                bar.update_progress(progress=(progress / total_length))

    return download

def modrinth_get_version_url(mod: ModDefinition) -> str:
    version = modrinth_api_call(
        f'version_file/{mod.sha1_hash}',
        params={ 'algorithm': 'sha1' }
        )
    version.raise_for_status()

    file = version.json()['files'][0]

    return file['url'], file['filename']

def curseforge_file_info(mod: ModDefinition) -> dict:
    info_request: requests.Response = requests.get(
                url=f'https://api.curseforge.com/v1/mods/{mod.mod_id}/files/{mod.version_id}',
                headers={
                    'x-api-key': CURSEFORGE_API_KEY
                }
            )
    
    info_request.raise_for_status()
    info_json: dict[str, dict[str, any]] = info_request.json()

    return {
        'url': info_json['data']['downloadUrl'],
        'file_name': info_json['data']['fileName']
    }

def curseforge_download(url: str, path: str, bar: ActiveBar = None):
    download: requests.Response = requests.get(
        url=url,
        headers={
            'x-api-key': CURSEFORGE_API_KEY
        },
        stream=True
    )

    download.raise_for_status()

    total_length: int = int(download.headers.get('content-length'), 0)
    block_size: int = 1024
    progress: int = 0
    last_update: float = 0

    if bar:
        bar.update_progress(progress=0, max=1)

    with open(path, "wb") as file:
        for data in download.iter_content(block_size):
            file.write(data)
            progress += len(data)

            if bar and (time.time() - last_update) >= .05:
                last_update = time.time()
                bar.update_progress(progress=(progress / total_length))



def debug_action(a: SyncAction):
    print(f'{a.action} {a.mod.name} ({a.mod.version})')

# Classes
class Result:
    def __init__(self, success: bool = True, result: str | None = None):
        self.success = success
        self.result = result

class ModParser:
    def __init__(self, zip_path: str, base_path: str, sha_1: str):
        self.zip_path: str = zip_path # readable extracted file path
        self.base_path: str = base_path
        self.sha_1: str = sha_1

    def parse(self) -> ModDefinition:
        neoforge_base_path: str = os.path.join(self.zip_path, "META-INF")
        neoforge_path: str = os.path.join(self.zip_path, "META-INF", "neoforge.mods.toml")
        fabric_path: str = os.path.join(self.zip_path, "META-INF", "MANIFEST.MF")

        result: ModDefinition = None

        if os.path.exists(neoforge_path):
            result = self.parse_neoforge(neoforge_base_path)
        elif os.path.exists(fabric_path):
            try:
                result = self.parse_fabric(fabric_path)
            except KeyError:
                pass

        if result == None:
            print(f'warning: Failed to parse {self.base_path}')
            result = ModDefinition(
                name='UNKNOWN',
                version='UNKNOWN',
                internal_mod_id='!UNKNOWN:' + uuid.uuid1().hex,
                mod_id=''
            )

        result.sha1_hash = self.sha_1
        result.sha512_hash = ''
        
        # with open(self.base_path, "rb") as file:
        #     result.sha1_hash = hashlib.file_digest(file, "sha1").hexdigest()
        #     result.sha512_hash = hashlib.file_digest(file, "sha512").hexdigest()
        
        result.file_name = os.path.basename(self.base_path)

        return result
        

    def parse_manifest(self, m: str) -> dict:
        lines = m.splitlines()
        result = {}

        for i in lines:
            split = i.split(": ", 1)

            if len(split) == 1: continue

            result[split[0]] = split[1]

        return result

    def parse_neoforge(self, base_path: str) -> dict:
        with open(os.path.join(base_path, 'neoforge.mods.toml'), "r") as file:
            toml = tomllib.loads(file.read())
        
        mod_information: dict = toml['mods'][0]

        if mod_information['version'] == '${file.jarVersion}':
            with open(os.path.join(base_path, 'MANIFEST.MF')) as manifest_file:
                manifest = self.parse_manifest(manifest_file.read())

                mod_information['version'] = manifest['Implementation-Version']

        return ModDefinition(
            name=mod_information['displayName'],
            version=mod_information['version'],
            internal_mod_id=mod_information['modId']
        )

    def parse_fabric(self, path: str) -> dict:
        with open(path, "r") as file:
            manifest = self.parse_manifest(file.read())

        return ModDefinition(
            name=manifest['Implementation-Title'],
            version=manifest['Implementation-Version'],
            internal_mod_id=manifest['Implementation-Title']
        )

class Synchroniser:
    def __init__(self, path: str, repository: str):
        self.path: str = path
        self.repository: str = repository
        self.defs_file_path: str = os.path.abspath( os.path.join(self.path, MOD_DEFS_FILE ))

    def main_logic(self):
        try:
            if lbs.battery_present() and not lbs.is_plugged_in():
                choice: bool = dialogs.yesno(
                    (
                        'The software has detected that your machine is running on battery power.\n'
                        'The following process is very CPU-intensive, and may consume large amounts of charge. '
                        'It may also be quicker to complete the process if you plug your machine in.\n\n'
                        'Please confirm whether you wish to continue.'
                    ), alert=True
                )

                if choice == "No": return dialogs.show_info("Cancelled")
        except Exception:
            pass

        try:
            defs_status, defs = self.generate_definitions()
        except Exception as e:
            # raise e
            print(exception_to_string(e))
            return dialogs.show_error('Failed to generate mod definitions: ' + exception_to_string(e))

        if defs_status == 0:
            dialogs.show_info('Client mod list updated.')
        
        try:
            server_mod_list = self.get_server_mod_list()
        except Exception as e:
            return dialogs.show_error('Failed to get server mod list: ' + exception_to_string(e))
        
        try:
            actions = self.generate_actions(defs, server_mod_list)
        except Exception as e:
            self.write_defs_file({})
            return dialogs.show_error("Your mod definitions file is corrupted, so it has been reset. Please run analysis again.")

        if len(actions) == 0:
            return dialogs.show_info("Your mod list is up to date!")

        ui = SyncTopLevel()
        ui.set_table(actions)

        def run():
            nonlocal self, actions, ui
            try:
                run_status = self.perform_actions(actions)
            except Exception as e:
                # raise e
                ui.root.destroy()
                print(traceback.format_exc())
                return dialogs.show_error('Failed to run actions: ' + exception_to_string(e))

            if run_status == 0:
                ui.root.destroy()

                try:
                    self.generate_definitions()
                except Exception as e:
                    dialogs.show_error("Couldn't generate mod definitions: " + exception_to_string(e))

                return dialogs.show_info("Mods synchronised successfully!")

        ui.buttons.button_start.configure(command=run)


    def read_defs_file(self):
        # print(self.defs_file_path)
        if os.path.exists(self.defs_file_path):
            # print("it exist")
            with open(self.defs_file_path, "r") as file:
                try:
                    return json.loads(file.read())
                except json.JSONDecodeError:
                    # print("bad json")
                    return []

        return []

    def write_defs_file(self, d: dict):
        with open(self.defs_file_path, "w") as file:
            file.write(json.dumps(d, indent=4))


    # TODO: Cleanup function: files in the defs that are not in the directory should be removed
    # TODO: After, test that all actions work
    def generate_definitions(self) -> tuple[int, list[dict] | None]:
        defs_file_path: str = os.path.abspath( os.path.join(self.path, MOD_DEFS_FILE ))
        defs: list[dict] = []
        total_mods: int = 0
        progress: int = 0

        # progress_bar = ProgressInterface(
        #     "",
        #     "Generating mod definitions. This will take a while."
        # )

        pw = ProgressWindow(description='Generating mod definitions. This will take a while.')

        # Returns 1 when no mods changed
        def run(self: Synchroniser, pw: ProgressWindow):
            nonlocal defs_file_path
            nonlocal total_mods, progress
            nonlocal defs
            
            mod_paths: list[str] = []
            filename_lookup: dict[str, dict] = {}
            current_mod_defs: list[dict] = []

            # Read mod defs file (if it exists)
            d = self.read_defs_file()

            for i in d:
                filename_lookup[i['file_name']] = i
                current_mod_defs.append(i)

            # Collect mod paths
            for file in os.listdir(self.path):
                if file.endswith(".jar") and not (file in filename_lookup):
                    mod_paths.append(os.path.join(self.path, file))

            total_mods = len(mod_paths)

            if total_mods == 0 and len(current_mod_defs) > 0:
                defs = current_mod_defs

            # Extract mod & manifests
            bar_total = pw.add_bar(Bar(
                label='Preparing...',
                order=1,
                id='main',
                mode='indeterminate'
            ))

            for mod in mod_paths:
                with open(mod, "rb") as file:
                    sha_1: str = hashlib.file_digest(file, "sha1").hexdigest()

                with tempfile.TemporaryDirectory() as tempdir:
                    try:
                        # with zipfile.ZipFile(mod) as zip:
                        #     zip.extractall(tempdir)
                        with zipfile.ZipFile(mod) as zip:
                            for f in zip.namelist():
                                if f.startswith("META-INF/"):
                                    print(f)
                                    zip.extract(f, tempdir)
                    except zipfile.BadZipFile:
                        continue

                    try:
                        parsed = ModParser(tempdir, mod, sha_1).parse()
                    except Exception as e:
                        dialogs.show_error(f"Error whilst parsing file {mod}: {exception_to_string(e)}")
                        raise e


                # Get mod ID
                if False:
                    hash_request = modrinth_api_call(f"version_file/{parsed.sha512_hash}", {'algorithm': 'sha512'})
                    if hash_request.status_code == 404:
                        parsed.mod_id = ""
                    else:
                        hash_request.raise_for_status()
                        version_data = hash_request.json()

                        parsed.mod_id = version_data['project_id']
                
                defs.append(parsed.to_dict())
                progress += 1

                bar_total.update_label(f'{total_mods - progress} mod(s) remaining')
                bar_total.update_progress(progress=progress, max=total_mods)
                # bar.set_progress(progress, total_mods)
                # bar.set_status(f'{total_mods - progress} mod(s) remaining')

            bar_total.update_progress(mode='indeterminate')

            bar_total.update_label('Cleaning up...')

            clean_defs = []

            for index, mod in enumerate(defs):
                if os.path.exists(os.path.join(self.path, mod['file_name'])):
                    clean_defs.append(mod)
                else:
                    print(f'Removing {mod['name']}')

            # for file_name, mod in filename_lookup:
            #     if not os.path.exists(os.path.join(self.path, file_name)):
            #         print(f'Removing {mod['name']}')
            #         del defs[index]
                

            bar_total.update_label('Saving...')
            # bar.set_status("Saving...")
            # bar.set_progress(1, 1)

            for i in current_mod_defs:
                found: bool = False
                for x in defs:
                    if i["file_name"] == x['file_name']:
                        found = True
                        break

                if found: continue

                clean_defs.append(i)
            
            self.write_defs_file(clean_defs)

            if total_mods == 0:
                return 1, clean_defs
            else:
                return 0, clean_defs

        # return run(self, pw)
        
        with concurrent.futures.ThreadPoolExecutor() as executor:
            future = executor.submit(run, self, pw)

            while future.running():
                pw.root.update()

            pw.destroy()

            return future.result()

    def get_server_mod_list(self):
        list_response = requests.get(f"https://api.github.com/repos/{self.repository}/contents/modlist.json")
        list_response.raise_for_status()

        modlist_json: str = base64.b64decode(list_response.json()['content'])

        return json.loads(modlist_json)['mod_list']

    # Generate a list of actions to do during sync
    # These actions are sent to the function doing the syncing
    def generate_actions(self, mod_defs: list[dict], server_mod_list: list[dict]) -> list[SyncAction]:
        actions: list[SyncAction] = []

        for server_mod in server_mod_list:
            local_found: bool = False
            for local_mod in mod_defs:
                if local_mod['internal_mod_id'] == server_mod['internal_mod_id']:
                    local_found = True
                    # Check if mod is active
                    if server_mod['status'] == 'removed':
                        actions.append(
                            SyncAction(ModDefinition.from_local_dict(local_mod), 'remove')
                        )
                    # Check if mod needs updating
                    elif server_mod['version'] != local_mod['version']:
                        print(f'"{server_mod['version']}" "{local_mod['version']}"')
                        actions.append(
                            SyncAction(ModDefinition.from_server_dict(server_mod, local_mod['file_name']), 'update')
                        )
                    # Check if hashes match
                    # elif server_mod['hash'] != local_mod['sha_1']:
                    #     actions.append(
                    #         SyncAction(ModDefinition.from_local_dict(local_mod), 'repair')
                    #     )

            if not local_found and server_mod['status'] == 'active':
                actions.append(
                    SyncAction(ModDefinition.from_server_dict(server_mod), 'add')
                )

        return actions

    def perform_actions(self, actions: list[SyncAction]) -> int:
        pw = ProgressWindow(description="Synchronising mods...")
        try:
            mod_defs = self.read_defs_file()
        except Exception as e:
            dialogs.show_error(f'Failed reading mod defs file: {exception_to_string(e)}')
            return 1

        def run(self: Synchroniser):
            nonlocal actions, pw, mod_defs

            bar_main = pw.add_bar(Bar(
                label=f'Performing {len(actions)} action(s)...',
                id='main',
                progress=0,
                max=len(actions),
                order=1
            ))

            bar_task = pw.add_bar(Bar(
                label='Preparing...',
                id='task',
                progress=0,
                max=1,
                order=2,
                bootstyle='secondary'
            ))

            actions_left: int = len(actions)

            for a in actions:
                debug_action(a)

            for a in actions:
                bar_task.update_label(f'{a.action} {a.mod.name}')
                bar_task.update_progress(max=1, progress=0)

                for index, mod_def in enumerate(mod_defs):
                    if mod_def['internal_mod_id'] == a.mod.internal_mod_id:
                        del mod_defs[index]
                        break

                match a.action:
                    case 'add' | 'repair' | 'update':
                        try:
                            match a.mod.source:
                                case 'modrinth':
                                    url, filename = modrinth_get_version_url(a.mod)

                                    download_name: str = a.mod.file_name
                                    if not a.mod.file_name:
                                        download_name = filename

                                    modrinth_download(
                                        url=url,
                                        path=os.path.join(self.path, download_name),
                                        bar=bar_task
                                    )
                                case 'curseforge':
                                    file_info = curseforge_file_info(a.mod)

                                    download_name: str = a.mod.file_name
                                    if not download_name:
                                        download_name = file_info['file_name']
                                    
                                    curseforge_download(
                                        url=file_info['url'],
                                        path=os.path.join(self.path, download_name),
                                        bar=bar_task
                                    )

                        except requests.HTTPError as e:
                            dialogs.show_error(
                                f'Failed downloading {a.mod.name}: HTTP {e.response.status_code} ({e.response.reason})'
                                )
                            return 1
                    case 'remove':
                        bar_task.update_progress(mode='indeterminate')
                        try:
                            os.remove(os.path.join(self.path, a.mod.file_name))
                        except Exception as e:
                            dialogs.show_error(f'Failed removing mod {a.mod.name}: {exception_to_string(e)}')
                            return 1

                actions_left -= 1
                bar_main.update_label(f'Performing {actions_left} action(s)...')
                bar_main.update_progress(progress=len(actions) - actions_left)

            self.write_defs_file(mod_defs)
            return 0

        with concurrent.futures.ThreadPoolExecutor() as executor:
            future = executor.submit(run, self)

            while future.running():
                pw.root.update()

            pw.destroy()

            return future.result()
        
                    


                        


if __name__ == "__main__":
    s = Synchroniser(input("> "), "Greenloop36/PCP-Craft_Modlist").generate_definitions()
