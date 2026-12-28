"""A newer helper takes the place of this one.

The add-on puts it ready, and either asks for it at once, or Home Assistant is restarted for some
other reason before that. Then it is there with the next start.

At once means: the integrations in processes of their own are unloaded, everything of this helper
is taken out of Home Assistant, and the new one begins as it would after a restart. That takes a few
seconds, in which only those integrations are not there. If the new one does not begin, this one
comes back."""

from __future__ import annotations

import logging
import shutil
from pathlib import Path
from typing import Any, Final
from uuid import uuid4

from homeassistant.config_entries import ConfigEntry, ConfigEntryState
from homeassistant.core import Event, HomeAssistant, callback

from .const import DOMAIN, VERSION

_LOGGER = logging.getLogger(__name__)

#: In the configuration directory. The add-on writes to it.
READY: Final = f"psm_isolated/.helper/{DOMAIN}"
#: The last event there is, once everything else has been closed.
_CLOSED: Final = "homeassistant_close"


@callback
def async_wait(hass: HomeAssistant) -> None:
    async def closed(_event: Event) -> None:
        await hass.async_add_executor_job(take_over, Path(hass.config.config_dir))

    hass.bus.async_listen_once(_CLOSED, closed)


def is_ready(config: Path) -> bool:
    return (config / READY / "manifest.json").is_file()


def take_over(config: Path) -> bool:
    """Whether there was one. If anything goes wrong, the one that is there stays."""
    old = _change_places(config)
    if old is not None:
        shutil.rmtree(old, ignore_errors=True)
    return old is not None


def _change_places(config: Path) -> Path | None:
    """Answers with where the one is now that was there before."""
    ready, here = config / READY, config / "custom_components" / DOMAIN
    if not is_ready(config):
        return None
    # By this name the add-on puts it back, should there be no time for the second step.
    old = here.with_name(f".psm-old-{DOMAIN}-{uuid4().hex}")
    try:
        here.rename(old)
        try:
            ready.rename(here)
        except OSError:
            old.rename(here)
            raise
    except OSError as err:
        _LOGGER.warning("The new helper could not take the place of this one: %s", err)
        return None
    return old


def _change_and_keep(config: Path) -> Path | None:
    """The same, and the last one is where Home Assistant does not find it: it looks at every
    folder next to this one, whatever its name."""
    if (old := _change_places(config)) is None:
        return None
    kept = (config / READY).with_name("last")
    shutil.rmtree(kept, ignore_errors=True)
    return old.rename(kept)


def _put_back(config: Path, old: Path) -> None:
    here = config / "custom_components" / DOMAIN
    shutil.rmtree(here, ignore_errors=True)
    old.rename(here)


class RenewError(Exception):
    """The one that was there goes on."""


async def async_renew(hass: HomeAssistant) -> None:
    """Now. What is imported later than this function is the new helper's."""
    from .isolation import moving
    from .isolation.stand_in import place
    from .reload import async_forget

    run, config = hass.async_add_executor_job, Path(hass.config.config_dir)
    if not await run(is_ready, config):
        raise RenewError("There is no newer helper")
    manager = hass.data[DOMAIN]["manager"]
    [own] = hass.config_entries.async_entries(DOMAIN)
    apart: dict[str, list[ConfigEntry]] = {}
    for domain in manager.extensions if manager is not None else ():
        apart[domain] = manager.set_up(domain)
        if why := await moving.async_why_not(hass, domain, apart[domain]):
            raise RenewError(f"{domain} goes on until the next restart: {why}")
    alone = [d for d, entries in apart.items() if not entries and d in hass.config.components]
    unloaded: list[ConfigEntry] = []
    for entry in (e for entries in apart.values() for e in entries):
        if not await hass.config_entries.async_unload(entry.entry_id):
            await _async_set_up(hass, unloaded)
            raise RenewError(f"{entry.title} refused to unload")
        unloaded.append(entry)

    async def clear() -> None:
        """Nothing of what is there now is to be found when the other one begins."""
        if (there := hass.data.get(DOMAIN, {}).get("manager")) is not None:
            await there.async_end()
        await hass.config_entries.async_unload(own.entry_id)
        places = {
            domain: (config / "custom_components" / domain, place(config, domain))
            for domain in (*apart, DOMAIN)
        }
        await moving.async_take(hass, moving.Its(places), look=False)
        for domain in places:
            async_forget(hass, domain)

    async def begin() -> bool:
        """Whether it does what it is there for, as far as the last one did."""
        await hass.config_entries.async_setup(own.entry_id)
        now: dict[str, Any] = hass.data.get(DOMAIN, {})
        return own.state is ConfigEntryState.LOADED and (
            manager is None or now.get("manager") is not None
        )

    await clear()
    old, works = await run(_change_and_keep, config), False
    try:
        works = await begin()
    except Exception:
        _LOGGER.exception("The new helper does not begin")
    if old is not None and not works:
        await clear()
        await run(_put_back, config, old)
        await begin()
    elif old is not None:
        await run(shutil.rmtree, old, True)
    await _async_set_up(hass, unloaded)
    for domain in alone:
        await moving.async_set_up_again(hass, domain)
    if old is None or not works:
        raise RenewError(f"The new helper does not work, and {VERSION} goes on (see the log)")


async def _async_set_up(hass: HomeAssistant, entries: list[ConfigEntry]) -> None:
    for entry in entries:
        if entry.state is not ConfigEntryState.LOADED:
            await hass.config_entries.async_setup(entry.entry_id)
