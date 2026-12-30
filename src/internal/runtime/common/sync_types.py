# Common Sync Types
# 25/12/2026

from typing import Literal

class SyncAction:
    def __init__(self, mod: ModDefinition, action: Literal["add", "update", "remove", "repair"]):
        self.mod = mod
        self.action: Literal["add", "update", "remove", "repair"] = action

class ModDefinition:
    def __init__(self, 
            name: str,
            version: str,
            internal_mod_id: str | None = None,
            file_name: str = None,
            sha512_hash: str = None,
            sha1_hash: str = None,
            mod_id: str = None,
            source: Literal['modrinth', 'curseforge'] = None,
            version_id: str = None
        ):
        self.name = name
        self.version = version
        self.file_name = file_name
        self.sha512_hash = sha512_hash
        self.sha1_hash = sha1_hash
        self.mod_id = mod_id
        self.internal_mod_id = internal_mod_id
        self.source: Literal['modrinth', 'curseforge'] = source
        self.version_id = version_id

    def to_dict(self) -> dict:
        return {
            'name': self.name,
            'version': self.version,
            'file_name': self.file_name,
            'sha_512': self.sha512_hash,
            'sha_1': self.sha1_hash,
            'mod_id': self.mod_id,
            'internal_mod_id': self.internal_mod_id
        }

    @staticmethod
    def from_local_dict(d: dict) -> ModDefinition:
        return ModDefinition(
            name=d['name'],
            version=d['version'],
            internal_mod_id=d['internal_mod_id'],
            file_name=d['file_name'],
            sha512_hash=d['sha_512'],
            sha1_hash=d['sha_1'],
            mod_id=d['mod_id']
        )

    @staticmethod
    def from_server_dict(d: dict, file_name: str | None = None) -> ModDefinition:
        return ModDefinition(
            name=d['name'],
            version=d['version'],
            sha512_hash=d['hash512'],
            sha1_hash=d['hash'],
            file_name=file_name,
            mod_id=d['mod_id'],
            internal_mod_id=d['internal_mod_id'],
            source=d['source'],
            version_id=d['version_id']
        )