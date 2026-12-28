import os
from datetime import datetime
from typing import Literal

ClientName = Literal['vanilla', 'prism', 'curseforge']

FRIENDLY_CLIENT_NAMES: dict[ClientName, str] = {
    'vanilla': "Vanilla (Minecraft Launcher)",
    'prism': "Prism Launcher",
    'curseforge': "CurseForge"
}

class Client:
    def __init__(self, name: ClientName, dir: str):
        self.name: ClientName = name
        self.dir = dir
        self.friendly_name: str = FRIENDLY_CLIENT_NAMES.get(name, f"<Client '{name}'>")

class Instance:
    def __init__(self, dir: str, name: str, last_played: int, loader: str, client: Client):
        self.dir: str = dir
        self.name: str = name
        self.last_played: int = last_played
        self.loader: str = loader
        self.client: Client = client
        # print(self.name, self.dir)

    def format_last_played(self) -> str:
        if self.last_played == -1:
            return 'Never'
        else:
            return datetime.fromtimestamp(self.last_played).strftime("%Y-%m-%d %H:%M:%S")

    def get_mod_path(self) -> str:
        return os.path.join(self.dir, 'mods')