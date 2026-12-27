"""Load an integration's new code without a restart of Home Assistant."""

from __future__ import annotations

import contextlib
import importlib
import logging
import shutil
import sys
from pathlib import Path
from typing import TYPE_CHECKING, Any

from homeassistant import loader
from homeassistant.config_entries import ConfigEntry, ConfigEntryState
from homeassistant.core import HomeAssistant, callback

from .const import DOMAIN

if TYPE_CHECKING:
    from .isolation.manager import Renewed

_LOGGER = logging.getLogger(__name__)


class ReloadError(Exception):
    """The integration could not be reloaded in place; a restart is needed."""

    code = "restart_required"


class SetUpError(ReloadError):
    """It has been loaded and does not work, and no restart will change that."""

    code = "not_set_up"


async def async_reload_integration(hass: HomeAssistant, domain: str) -> dict[str, Any]:
    """Unload a custom integration's config entries, forget its code, set the entries up again."""
    if domain == DOMAIN or not domain.isidentifier():
        raise ReloadError(f"{domain!r} can't be reloaded")
    try:
        integration = await loader.async_get_integration(hass, domain)
    except loader.IntegrationNotFound:
        async_forget(
            hass, domain
        )  # newly installed: rescan custom_components, which was read at startup
        try:
            integration = await loader.async_get_integration(hass, domain)
        except loader.IntegrationNotFound as err:
            raise ReloadError(f"{domain} isn't installed") from err
    if integration.is_built_in:
        raise ReloadError(f"{domain} is part of Home Assistant itself")
    await hass.async_add_executor_job(_drop_bytecode, Path(integration.file_path))
    if (renewed := await _renew_isolated(hass, domain)) is not None:
        broken = [e.title for e in renewed.entries if e.state is ConfigEntryState.SETUP_ERROR]
        _check([*broken, *renewed.failed])
        new = await loader.async_get_integration(hass, domain)
        return {
            "domain": domain, "version": str(new.version) if new.version else None,
            "entries": len(renewed.entries), "stays": renewed.stays,
            "isolated": domain in hass.data[DOMAIN]["manager"].extensions,
        }  # fmt: skip

    # Also one that failed: the new code may be there to mend that.
    up = (ConfigEntryState.LOADED, ConfigEntryState.SETUP_ERROR)
    loaded = [e for e in hass.config_entries.async_entries(domain) if e.state in up]
    unloaded: list[ConfigEntry] = []
    for entry in loaded:
        if not await hass.config_entries.async_unload(entry.entry_id):
            for (
                done
            ) in unloaded:  # put back what we took down; the old code is still the one cached
                await hass.config_entries.async_setup(done.entry_id)
            raise ReloadError(f"{entry.title} refused to unload")
        unloaded.append(entry)

    await hass.async_add_executor_job(_drop_bytecode, Path(integration.file_path))
    async_forget(hass, domain)

    failed = []
    for entry in loaded:
        if entry.state is ConfigEntryState.LOADED:
            continue  # the first setup ran the integration's setup, which may load the rest
        try:
            ok = await hass.config_entries.async_setup(entry.entry_id)
        except Exception:  # noqa: BLE001 - report, don't leave the caller guessing
            _LOGGER.exception("Setting up %s with its new code failed", entry.title)
            ok = False
        if not ok and entry.state is not ConfigEntryState.LOADED:
            failed.append(entry.title)
    _check(failed)
    new = await loader.async_get_integration(hass, domain)
    return {
        "domain": domain,
        "version": str(new.version) if new.version else None,
        "entries": len(loaded),
    }


def _check(failed: list[str]) -> None:
    if failed:
        raise SetUpError(
            f"the new code is loaded, but {', '.join(failed)} failed to set up (see the log)"
        )


async def _renew_isolated(hass: HomeAssistant, domain: str) -> Renewed | None:
    """If it runs in a process of its own, give it another one, and if it is to move, move it."""
    if (manager := hass.data.get(DOMAIN, {}).get("manager")) is None:
        return None
    from .isolation.manager import NeedsRestartError

    try:
        return await manager.async_renew(domain, lambda: async_forget(hass, domain))
    except NeedsRestartError as err:
        raise ReloadError(str(err)) from err


def _drop_bytecode(path: Path) -> None:
    """Stale .pyc files could shadow new sources written within the same second."""
    for cache in path.rglob("__pycache__"):
        shutil.rmtree(cache, ignore_errors=True)


@callback
def async_forget(hass: HomeAssistant, domain: str) -> None:
    """Drop everything Home Assistant caches about an integration's code, so the next setup imports
    it afresh."""
    package = f"{loader.PACKAGE_CUSTOM_COMPONENTS}.{domain}"
    for name in [n for n in sys.modules if n == package or n.startswith(package + ".")]:
        del sys.modules[name]
    components = hass.data.get(loader.DATA_COMPONENTS, {})
    for key in [k for k in components if k == domain or k.startswith(domain + ".")]:
        del components[key]
    missing = hass.data.get(loader.DATA_MISSING_PLATFORMS, {})
    for key in [k for k in missing if k.startswith(domain + ".")]:
        del missing[key]
    hass.data.get(loader.DATA_INTEGRATIONS, {}).pop(domain, None)
    if isinstance(hass.data.get(loader.DATA_CUSTOM_COMPONENTS), dict):
        del hass.data[
            loader.DATA_CUSTOM_COMPONENTS
        ]  # rescan custom_components: new manifest and version
    importlib.invalidate_caches()
    # Its texts may be the old ones for a while then, and that is all.
    with contextlib.suppress(Exception):
        from homeassistant.helpers.translation import async_invalidate_translations

        async_invalidate_translations(hass, {domain})
    # Others may have asked for parts of it, such as its diagnostics. They are to ask again.
    with contextlib.suppress(Exception):
        for platform in hass.data.get("integration_platforms", ()):
            platform.seen_components.discard(domain)
    # That it could not be set up it would remember until the next restart, and not try again.
    with contextlib.suppress(Exception):
        from homeassistant import setup

        tried = hass.data.get(getattr(setup, "_DATA_SETUP", "setup_tasks"), {})
        if domain in tried and tried[domain].done():
            del tried[domain]
    # Without this, setting the entries up again would skip the integration's own async_setup.
    if domain in hass.config.components:
        hass.config.components.remove(domain)  # (it refuses discard)
    # Of a platform that is listed there it would think that importing it takes no time, and do that
    # on the loop. It refuses to take those off, so this goes past it.
    for name in [n for n in hass.config.components if n.startswith(domain + ".")]:
        set.discard(hass.config.components, name)
