"""In Home Assistant: what extensions keep with ``homeassistant.helpers.storage``.

It is all in one directory, along with the accounts, tokens and passwords of everybody. An extension
does not see that directory. It gets its own files out of it here, and nobody else's."""

from __future__ import annotations

import os
import re
import tempfile
from pathlib import Path
from typing import Any, Final

import homeassistant

from .objects import Refusals

#: How files begin that are being written. What is left of them after a crash is taken away.
UNFINISHED: Final = ".psm-writing-"
#: Of Home Assistant itself, and not named after one of its integrations.
_CORES: Final = frozenset({"auth", "auth_module", "auth_provider", "core", "homeassistant"})


class Files:
    def __init__(self, hass: Any, domain: str, access: dict[str, Any], refusals: Refusals) -> None:
        self._hass, self._domain, self._refusals = hass, domain, refusals
        #: Of others, by name.
        self._also = frozenset((access.get("shares") or {}).get("storage") or ())
        self._folder = Path(hass.config.path(".storage"))

    def _whose(self, key: str) -> str | None:
        """The integration that keeps something under this name, going by how they are named."""
        parts = re.split(r"([._/])", key)
        for some in range(len(parts), 0, -2):
            name = "".join(parts[:some])
            if name == self._domain or name in _CORES:
                return name
            for folder in (Path(homeassistant.__file__).with_name("components"),
                           self._hass.config.path("custom_components")):  # fmt: skip
                if Path(folder, name, "manifest.json").is_file():
                    return name
        return None

    def _path(self, key: str) -> Path:
        path = self._folder / key
        if ".." in path.parts or self._folder not in path.parents:
            raise PermissionError(f"{key} is not a name for something to keep")
        if key.startswith("psm_"):
            raise PermissionError("What extensions may do is not for them to know or to change")
        whose = self._whose(key)
        if whose not in (None, self._domain) and key not in self._also:
            self._refusals.add(f"what {whose} has stored as {key}", {"storage": key})
            raise PermissionError(f"What is kept as {key} belongs to {whose}, not {self._domain}")
        return path

    async def async_load(self, key: str) -> bytes | None:
        def load() -> bytes | None:
            try:
                return self._path(key).read_bytes()
            except FileNotFoundError:
                return None

        return await self._hass.async_add_executor_job(load)

    async def async_write(
        self, key: str, private: bool, atomic: bool, mode: str, data: str | bytes
    ) -> None:
        def write() -> None:
            path = self._path(key)
            path.parent.mkdir(parents=True, exist_ok=True)
            # Always as a whole, or it would be neither the old nor the new after a power cut.
            fresh, name = tempfile.mkstemp(dir=path.parent, prefix=UNFINISHED)
            try:
                with open(fresh, mode, encoding=None if "b" in mode else "utf-8") as file:
                    file.write(data)
                    if atomic:
                        file.flush()
                        os.fsync(fresh)
                os.chmod(name, 0o600 if private else 0o644)
                os.replace(name, path)
            except BaseException:
                os.unlink(name)
                raise

        await self._hass.async_add_executor_job(write)

    async def async_move_corrupt(self, key: str, postfix: str) -> str:
        def move() -> str:
            path = self._path(key)
            return str(path.rename(self._path(key + postfix)))

        return await self._hass.async_add_executor_job(move)

    async def async_remove(self, key: str) -> None:
        await self._hass.async_add_executor_job(lambda: self._path(key).unlink(missing_ok=True))
