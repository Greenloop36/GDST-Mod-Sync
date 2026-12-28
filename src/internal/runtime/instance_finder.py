# Instance Finder
# Locate instances and pre-fill the mods folder
# 2026/12/28

import pathlib
import os
import configparser, json
import time

from datetime import datetime
from typing import Literal

VANILLA_CLIENT_DIR: str = 'AppData/Roaming/.minecraft'
PRISM_INSTANCES_DIR: str = 'AppData/Roaming/PrismLauncher/instances'
CURSEFORGE_INSTANCES_DIR: str = 'curseforge/minecraft/Instances'

ClientName = Literal['vanilla', 'prism', 'curseforge']

class Client:
    def __init__(self, name: ClientName, dir: str):
        self.name: ClientName = name
        self.dir = dir

class Instance:
    def __init__(self, dir: str, name: str, last_played: int, loader: str):
        self.dir: str = dir
        self.name: str = name
        self.last_played: int = last_played
        self.loader: str = loader

    def format_last_played(self) -> str:
        if self.last_played == -1:
            return 'Never'
        else:
            return datetime.fromtimestamp(self.last_played).strftime("%Y-%m-%d %H:%M:%S")

    def get_mod_path(self) -> str:
        return os.path.join(self.dir, 'mods')

class InstanceParser:
    def __init__(self, dir: str):
        self.dir: str = dir

class PrismParser(InstanceParser):
    def parse(self) -> list[Instance]:
        dirs = os.listdir(self.dir)
        instances: list[Instance] = []

        for i in dirs:
            path = os.path.join(self.dir, i)
            if not os.path.isdir(path): continue

            instance_cfg = os.path.join(path, 'instance.cfg')
            pack_metadata = os.path.join(path, 'mmc-pack.json')
            if not os.path.exists(instance_cfg): continue

            name: str = None
            last_played: int = None
            loader: str = '<Unknown Loader>'

            with open(instance_cfg, "r") as file:
                cfg = configparser.ConfigParser()
                cfg.read_file(file)

                name = cfg['General'].get('name', '<Unknown Instance>')
                last_played = cfg['General'].get('lastLaunchTime', None)

                if last_played == None:
                    last_played = -1
                else:
                    last_played = int(last_played) / 1000.0

            if os.path.exists(pack_metadata):
                with open(pack_metadata, "r") as file:
                    meta: dict[str, list[dict]] = json.load(file)
                    mc_version: str = '<Unknown Minecraft Version>'
                    loader_name: str = 'Vanilla'

                    if 'components' in meta:
                        for c in meta['components']:
                            if c.get('dependencyOnly', None) == True: continue
                            if not ('uid' in c): continue

                            match c['uid']:
                                case 'net.minecraft':
                                    mc_version = c.get('cachedVersion', '<Unknown Minecraft Version>')
                                case _:
                                    loader_name = f'{c.get('cachedName', '<Unknown Loader>')} ({c.get('cachedVersion', '<Unknown Loader Version>')})'

                    loader = f'{loader_name} {mc_version}'
            
            instances.append(Instance(
                dir=self.dir,
                name=name,
                last_played=last_played,
                loader=loader
            ))

        return instances

class CurseForgeParser(InstanceParser):
    def parse(self) -> list[Instance]:
        dirs = os.listdir(self.dir)
        instances: list[Instance] = []

        for d in dirs:
            path = os.path.join(self.dir, d)
            if not os.path.isdir(path): continue

            minecraft_instance = os.path.join(path, 'minecraftinstance.json')
            if not os.path.exists(minecraft_instance): continue
            # name: str = None
            # base_version: str = None
            # loader: str = None

            with open(minecraft_instance, "r", encoding='utf-8') as file:
                data: dict[str, dict[str, any]] = json.load(file)

                name: str = data.get('name', '<Unknown Instance>')
                base_version: str = data.get('gameVersion', '<Unknown Minecraft Version>')
                manifest: dict = data.get('manifest', [])
                last_played: str = data.get('lastPlayed', None)

                if not manifest: continue

                if last_played and last_played == '0001-01-01T00:00:00':
                    last_played: int = -1
                elif last_played:
                    last_played: int = datetime.fromisoformat(last_played).timestamp()
                else:
                    last_played: int = -1

                if not 'minecraft' in manifest: continue
                loader: str = '<Unknown Modloader>'

                for m in manifest['minecraft']['modLoaders']:
                    if m.get('primary', False) == True:
                        loader = m['id']
                        break

                instances.append(Instance(
                    dir=self.dir,
                    name=name,
                    last_played=last_played,
                    loader=f'{base_version} ({loader})'
                ))

        return instances

class InstanceFinder:
    def __init__(self):
        pass

    @staticmethod
    def get_available_clients() -> list[Client]:
        user_folder = str(pathlib.Path.home())

        vanilla_dir = os.path.join(user_folder, VANILLA_CLIENT_DIR)
        prism_dir = os.path.join(user_folder, PRISM_INSTANCES_DIR)
        curseforge_dir = os.path.join(user_folder, CURSEFORGE_INSTANCES_DIR)

        clients = []

        if os.path.exists(vanilla_dir):
            clients.append(Client(
                name='vanilla',
                dir=vanilla_dir
            ))
        if os.path.exists(prism_dir):
            clients.append(Client(
                name='prism',
                dir=prism_dir
            ))
        if os.path.exists(curseforge_dir):
            clients.append(Client(
                name='curseforge',
                dir=curseforge_dir
            ))

        return clients

    @staticmethod
    def get_instance_list(client: Client) -> list[Instance]:
        if client.name == 'prism':
            return PrismParser(client.dir).parse()
        elif client.name == 'curseforge':
            return CurseForgeParser(client.dir).parse()
        else:
            return []

# Add CurseForge support
# then connect ts to ui
# done ez
    
if __name__ == "__main__":
    x = InstanceFinder().get_available_clients()

    for c in x:
        print("\n", c.name, c.dir)
        for i in InstanceFinder.get_instance_list(c):
            # print(i.name, i.last_played, i.loader)
            print(f'Instance "{i.name}", running {i.loader}: Last played {i.format_last_played()}')

    