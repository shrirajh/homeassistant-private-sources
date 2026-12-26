"""What an extension keeps with ``homeassistant.helpers.storage``.

That is with everybody's credentials, in a directory that is not to be seen from here. So Home
Assistant reads and writes it, once it knows whose it is (files.py). There are two ways to have its
``Store`` do that. The first replaces only what touches files, and is as good as nothing changed.
That is a class which is none of our business and may be gone any day. The second replaces the
methods that everybody uses, which have been the same for years."""

from __future__ import annotations

import asyncio
import json
from collections.abc import Callable
from typing import Any

from .parts import part


def go_through(files: Callable[[], Any]) -> None:
    """For this process, before anything imports what is changed here."""
    with part("storage"):
        from homeassistant.helpers import storage

        try:
            _by_its_files(storage, files)
        except (ImportError, AttributeError, TypeError):
            _by_its_methods(storage, files)


def _by_its_files(storage: Any, files: Callable[[], Any]) -> None:
    from homeassistant.exceptions import HomeAssistantError
    from homeassistant.util.json import JSON_DECODE_EXCEPTIONS, json_loads

    class Io(storage._FileStoreIO):
        async def async_load(self) -> Any:
            found = await files().async_load(self._key)
            try:
                return {} if found is None else json_loads(found)
            except JSON_DECODE_EXCEPTIONS as err:  # said in the way that has it put aside
                raise HomeAssistantError(f"Error while loading {self.path}: {err}") from err

        async def async_write(self, mode: str, json_data: str | bytes) -> None:
            await files().async_write(
                self._key, self._private, self._atomic_writes, mode, json_data
            )

        async def async_move_corrupt(self, postfix: str) -> str:
            return await files().async_move_corrupt(self._key, postfix)

        async def async_remove(self) -> None:
            await files().async_remove(self._key)

        def async_invalidate_cache(self) -> None: ...

    Io.__name__ = Io.__qualname__ = "_FileStoreIO"
    storage._FileStoreIO = Io


def _by_its_methods(storage: Any, files: Callable[[], Any]) -> None:
    kind = storage.Store
    begin = kind.__init__

    def __init__(self: Any, hass: Any, version: int, key: str, *args: Any, **more: Any) -> None:
        begin(self, hass, version, key, *args, **more)
        self._psm = {
            "hass": hass, "key": key, "version": version, "minor": more.get("minor_version", 1),
            "private": bool(more.get("private", False)), "encoder": more.get("encoder"),
            "atomic": bool(more.get("atomic_writes", False)), "later": None, "timer": None,
            "end": None, "lock": asyncio.Lock(),
        }  # fmt: skip

    async def async_load(self: Any) -> Any:
        about = self._psm
        if about["later"] is not None:
            return about["later"]()  # not written yet, and newer than what is there
        async with about["lock"]:
            found = await files().async_load(about["key"])
        if found is None:
            return None
        try:
            whole = json.loads(found)
        except ValueError:
            await files().async_move_corrupt(about["key"], ".corrupt")
            return None
        was = whole["version"], whole.get("minor_version", 1)
        if was == (about["version"], about["minor"]):
            return whole["data"]
        migrated = await self._async_migrate_func(*was, whole["data"])
        await self.async_save(migrated)
        return migrated

    async def write(about: dict[str, Any], data: Any) -> None:
        if about["timer"] is not None:
            about["timer"].cancel()
        about["later"] = about["timer"] = None
        whole = {"version": about["version"], "minor_version": about["minor"],
                 "key": about["key"], "data": data}  # fmt: skip
        encoder = about["encoder"]
        if encoder is None:
            from homeassistant.helpers.json import JSONEncoder as encoder
        text = json.dumps(whole, indent=2, cls=encoder, ensure_ascii=False)
        async with about["lock"]:
            await files().async_write(about["key"], about["private"], about["atomic"], "w", text)

    async def write_later(about: dict[str, Any]) -> None:
        if about["later"] is not None:
            await write(about, about["later"]())

    async def async_save(self: Any, data: Any) -> None:
        await write(self._psm, data)

    def async_delay_save(self: Any, data_func: Callable[[], Any], delay: float = 0) -> None:
        about, hass = self._psm, self._psm["hass"]
        if about["timer"] is not None:
            about["timer"].cancel()
        about["later"] = data_func
        about["timer"] = hass.loop.call_later(
            delay, lambda: hass.async_create_task(write_later(about))
        )
        if about["end"] is None:

            async def at_the_end(_event: Any) -> None:
                await write_later(about)

            about["end"] = hass.bus.async_listen_once("homeassistant_final_write", at_the_end)

    async def async_remove(self: Any) -> None:
        about = self._psm
        if about["timer"] is not None:
            about["timer"].cancel()
        about["later"] = about["timer"] = None
        async with about["lock"]:
            await files().async_remove(about["key"])

    async_delay_save._hass_callback = True  # type: ignore[attr-defined]
    for method in (__init__, async_load, async_save, async_delay_save, async_remove):
        setattr(kind, method.__name__, method)
