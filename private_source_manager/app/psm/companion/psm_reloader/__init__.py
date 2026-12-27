"""Private Source Manager helper: what the add-on needs done inside Home Assistant.

- Load an integration's new code without a restart (reload.py), when the add-on asks for it over an
  admin-only websocket command (commands.py).
- Run integrations in processes of their own (isolation).
- Trust the certificate authorities that the add-on keeps (certificates.py).
- Keep the errors that extensions log, by whose they are (logged.py).
- Watch for freezes, and write down which integration was running (freeze.py).
- Make room for a newer version of itself when Home Assistant stops (renew.py).

Every integration in a process of its own depends on this one. If this did not load, none of them
would. So nothing of Home Assistant's is taken for granted here: each of these is a part of its own
(isolation/parts.py), and what does not work any more is in the repairs (issues.py)."""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import TYPE_CHECKING, Any

from .const import DOMAIN, FREEZES
from .isolation.parts import lost, part, works
from .isolation.stand_in import look_again

# Here and not where they are used, for this is imported off the loop.
with part("commands"):
    from . import commands
with part("reload"):
    from . import reload  # noqa: F401
with part("certificates"):
    from . import certificates, trust
with part("freezes"):
    from . import freeze
with part("errors"):
    from . import logged
with part("isolation"):
    from .isolation import manager, objects
with part("issues"):
    from . import issues
with part("sign-in"):
    from . import signin
with part("renewal"):
    from . import renew

if TYPE_CHECKING:
    from homeassistant.config_entries import ConfigEntry
    from homeassistant.core import HomeAssistant


async def async_setup(hass: HomeAssistant, config: dict[str, Any]) -> bool:
    """Before any integration that runs in a process of its own, for they all depend on this."""
    state = hass.data.setdefault(DOMAIN, {})
    state.update(lock=asyncio.Lock(), manager=None)
    with part("commands"):
        commands.async_register(hass)
    with part("errors"):
        logged.async_watch(hass)  # before the first of them begins
    await hass.async_add_executor_job(look_again, Path(hass.config.config_dir), _versions())
    if works("isolation"):
        with part("protection"):
            objects.kinds(hass)
        if works("protection"):
            await _async_isolate(hass, state)
        else:
            lost("isolation", "It could not be made sure that they stay within their limits")
    with part("issues"):
        issues.async_watch(hass)
    with part("sign-in"):
        await signin.async_guard(hass)
    with part("renewal"):
        renew.async_wait(hass)
    return True


def _versions() -> str:
    """Of what decides whether integrations can run in processes of their own."""
    from .const import VERSION

    try:
        from homeassistant.const import __version__
    except ImportError:
        __version__ = "?"
    return f"{__version__} {VERSION}"


async def _async_isolate(hass: HomeAssistant, state: dict[str, Any]) -> None:
    with part("isolation"):
        folder = Path(hass.config.path("psm_certificates"))

        # Not if that part is gone, and then they do without.
        def environment(room: Path) -> dict[str, str]:
            return certificates.environment(folder, room) if works("certificates") else {}

        def authorities() -> list[str]:
            return certificates.authorities(folder) if works("certificates") else []

        found = manager.Manager(hass, environment, authorities)
        await found.async_load()
        state["manager"] = found
        with part("machines"):
            manager.serve_agent(hass)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    # Before anything else in here: others are starting too, and may want to connect.
    with part("certificates"):
        await trust.async_trust(hass)
    hass.data[DOMAIN]["active"] = True
    with part("errors"):
        logged.async_watch(hass)
    with part("freezes"):
        await freeze.async_watch(hass, entry, FREEZES)
    with part("issues"):
        issues.async_tell(hass)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    with part("errors"):
        logged.async_stop(hass)
    # Websocket commands can't be unregistered; they refuse while inactive.
    hass.data.get(DOMAIN, {})["active"] = False
    return True
