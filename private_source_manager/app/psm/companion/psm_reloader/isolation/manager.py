"""All the extensions that the add-on has installed to run in processes of their own."""

from __future__ import annotations

import asyncio
import contextlib
import hashlib
import json
import logging
import os
import shutil
import sys
from pathlib import Path
from typing import Any, Final

from homeassistant.config_entries import ConfigEntry, ConfigEntryState
from homeassistant.core import HomeAssistant

from . import agent, files, host, rooms
from .history import History
from .machines import Machine, MachineError, Machines
from .packages import Packages
from .parts import part

_LOGGER = logging.getLogger(__name__)

FOLDER: Final = "psm_isolated"  # in the configuration directory, and the add-on's to write
SETTINGS: Final = "isolation.json"
#: What another machine runs is fetched from here. Nothing in it is a secret.
AGENT_PATH: Final = "/api/psm_reloader/agent.pyz"


def serve_agent(hass: HomeAssistant) -> None:
    """What another machine runs. Whoever starts it there has its checksum from the add-on."""
    if hass.http is None:
        return
    from aiohttp import web

    from .web import view_class

    async def get(_self: Any, _request: web.Request) -> web.Response:
        body = await hass.async_add_executor_job(agent.make_bundle)
        return web.Response(body=body, content_type="application/zip")

    about = {"url": AGENT_PATH, "name": "api:psm_reloader:agent", "requires_auth": False}
    hass.http.register_view(type("AgentView", (view_class(),), {**about, "get": get})())


class Manager:
    def __init__(self, hass: HomeAssistant, environment: Any, authorities: Any) -> None:
        self._hass, self._environment, self._authorities = hass, environment, authorities
        self._folder = Path(hass.config.path(FOLDER))
        self.extensions: dict[str, host.Extension] = {}
        self.machines = Machines(Path(hass.config.config_dir))
        self.history: History | None = None
        host._find_extension = self._find

    async def async_load(self) -> None:
        """Know them all. Their processes start when Home Assistant asks for them."""

        def there() -> list[str]:
            return [p.parent.name for p in self._folder.glob(f"*/{SETTINGS}")]

        await self._hass.async_add_executor_job(self._sweep)
        with part("history"):
            history = History(self._hass)
            await history.async_load()
            self.history = history
        for domain in await self._hass.async_add_executor_job(there):
            await self._hass.async_add_executor_job(self._find, domain)
        with part("history"):
            await self._async_compare()
        self._hass.bus.async_listen_once("homeassistant_close", self._async_stop)

    async def _async_compare(self) -> None:
        """With what there was the last time, for the add-on may have been at work in between."""
        for extension in self.extensions.values():
            await extension.async_remember()
        for domain in [d for d in self.history.known if d not in self.extensions]:
            await self._async_left(domain)
        self.history.begun()

    async def _async_left(self, domain: str) -> None:
        """It is no longer one of these: gone, or in Home Assistant, where nothing limits it."""
        if self.history is None:
            return
        code = Path(self._hass.config.path("custom_components", domain))
        name = await self._hass.async_add_executor_job(host.name_of, code)
        if name is not None:
            await self.history.async_inside(domain, name)
        else:
            await self.history.async_gone(domain)

    def _find(self, domain: str) -> host.Extension | None:
        """In a thread: the one for this domain, as it is on the disk now."""
        try:
            settings = json.loads((self._folder / domain / SETTINGS).read_text(encoding="utf-8"))
        except (OSError, ValueError) as err:
            if not isinstance(err, FileNotFoundError):
                _LOGGER.error("Could not read what %s may do: %s", domain, err)
            return None
        if (extension := self.extensions.get(domain)) is None:
            extension = self.extensions[domain] = host.Extension(
                self._hass, domain, self._folder / domain, environment=self._environment,
                authorities=self._authorities,
            )  # fmt: skip
        extension.access = settings.get("access") or {}
        extension.changed_by = settings.get("changed_by")
        extension.history = self.history
        extension.machine = settings.get("machine")
        extension.read = settings.get("read") or {}
        extension.compiled = settings.get("compiled") or {}
        return extension

    async def async_renew(self, domain: str, forget: Any) -> list[ConfigEntry] | None:
        """Run the code there is now, and with what it may do now. Answers with the entries that
        were set up again, or None if it is not one of these.

        ``forget`` makes Home Assistant forget what it knows about the integration."""
        extension = await self._hass.async_add_executor_job(self._find, domain)
        module = sys.modules.get(f"custom_components.{domain}")
        if module is not None and hasattr(module, "_psm_stand_in") != (extension is not None):
            raise NeedsRestartError(
                f"{domain} has been running {'inside' if extension else 'outside'} Home Assistant, "
                "and moves with the next restart"
            )
        if extension is None:
            return None

        # Also one that failed: the new code may be there to mend that.
        up = [ConfigEntryState.LOADED, ConfigEntryState.SETUP_RETRY, ConfigEntryState.SETUP_ERROR]
        if domain not in self._hass.config.components:
            up.append(ConfigEntryState.NOT_LOADED)  # it did not get as far as its entries
        there = self._hass.config_entries.async_entries(
            domain, include_ignore=False, include_disabled=False
        )
        entries = [e for e in there if e.state in up]
        for entry in entries:
            if entry.state is not ConfigEntryState.NOT_LOADED:
                await self._hass.config_entries.async_unload(entry.entry_id)
        extension.async_end()
        if not entries and domain in self._hass.config.components:
            # From configuration.yaml. The new process is told of that configuration by itself.
            await extension.async_ready()
            return []
        extension.forget_setup()
        forget()
        for entry in entries:
            if entry.state is not ConfigEntryState.LOADED:
                await self._hass.config_entries.async_setup(entry.entry_id)
        return entries

    async def async_drop(self, domain: str) -> None:
        """It has been removed."""
        if (extension := self.extensions.pop(domain, None)) is not None:
            await extension.async_stop()
            await self._hass.async_add_executor_job(self._clean_up_after, domain, extension.machine)
            with part("history"):
                await self._async_left(domain)

    def _clean_up_after(self, domain: str, machine: str | None) -> None:
        Packages(domain, []).forget()
        if machine is not None:
            try:
                self.machines.left_by(domain, machine)
            except MachineError as err:
                _LOGGER.warning("The files of %s are still on %s: %s", domain, machine, err)

    def _sweep(self) -> None:
        """What an earlier Home Assistant did not get to, if it was ended all of a sudden."""
        rooms.sweep()
        for left in self._folder.glob("*/handed/*"):
            shutil.rmtree(left, ignore_errors=True)
        for left in Path(self._hass.config.path(".storage")).glob(f"{files.UNFINISHED}*"):
            with contextlib.suppress(OSError):
                left.unlink()

    async def _async_stop(self, _event: Any) -> None:
        # They have been told of this as well, and may still be closing what they have open.
        await asyncio.sleep(0)
        await asyncio.gather(*(e.async_settle() for e in self.extensions.values()))
        while self.extensions:
            with contextlib.suppress(Exception):
                await self.extensions.popitem()[1].async_stop()

    # --- other machines ---------------------------------------------------------------------

    async def async_machines(self) -> dict[str, Any]:
        """Those there are, whether they answer, and how to start another one."""

        def look(machine: Machine) -> dict[str, Any]:
            try:
                return {**machine.as_dict(), **machine.about(), "problem": None}
            except MachineError as err:
                return {**machine.as_dict(), "problem": str(err)}

        from homeassistant.const import __version__

        run = self._hass.async_add_executor_job
        machines = await run(self.machines.all)
        bundle = await run(agent.make_bundle)
        return {
            "machines": await asyncio.gather(*(run(look, m) for m in machines)),
            "home_assistant": __version__, "port": agent.PORT,
            "sha256": hashlib.sha256(bundle).hexdigest(), "path": AGENT_PATH, "url": self._url(),
        }  # fmt: skip

    def _url(self) -> str | None:
        """Where another machine in the house finds this Home Assistant."""
        with part("machines"):
            from homeassistant.helpers import network

            with contextlib.suppress(network.NoURLAvailableError):
                return network.get_url(self._hass, allow_cloud=False, prefer_external=False)
        return None

    async def async_usage(self, disk: bool) -> dict[str, Any]:
        """What each takes of its machine, and what this one has. ``disk`` takes longer."""

        def look() -> dict[str, Any]:
            room = shutil.disk_usage(self._hass.config.config_dir)
            return {
                "processors": os.cpu_count() or 1, "free": room.free, "disk": room.total,
                "memory": os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES"),
                "extensions": {
                    domain: {"machine": one.machine, "running": one.runtime is not None,
                             **one.usage(disk)}
                    for domain, one in list(self.extensions.items())
                },
            }  # fmt: skip

        return await self._hass.async_add_executor_job(look)

    async def async_about(self) -> dict[str, dict[str, Any]]:
        """For the add-on's page."""

        def look() -> dict[str, dict[str, Any]]:
            found = {}
            for domain, extension in list(self.extensions.items()):
                worker = extension.process
                found[domain] = {
                    "running": extension.runtime is not None,
                    "machine": extension.machine,
                    "pid": worker.pid if worker else None,
                    "not_confined": worker.missing if worker else [],
                    "ended": extension.ended,
                    "uses": dict(extension.uses),
                    **extension.state(),
                }
            return found

        return await self._hass.async_add_executor_job(look)


class NeedsRestartError(Exception):
    """What runs now cannot be taken out of where it runs."""
