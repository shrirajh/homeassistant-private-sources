"""Load an integration's new code without a restart of Home Assistant."""

from __future__ import annotations

import contextlib
import importlib
import importlib.metadata
import logging
import re
import shutil
import sys
from pathlib import Path
from typing import TYPE_CHECKING, Any

from homeassistant import loader
from homeassistant.config_entries import ConfigEntry, ConfigEntryState
from homeassistant.core import HomeAssistant, callback

from .const import DOMAIN
from .isolation.stand_in import requirements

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
    await _async_packages(hass, domain, Path(integration.file_path))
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


async def _async_packages(hass: HomeAssistant, domain: str, code: Path) -> None:
    """Install what the new code asks for while the one before still runs, for it may take minutes
    or fail. One that runs in a process of its own asks for nothing in here, and gets its own."""
    if hass.config.skip_pip:
        return
    try:
        from homeassistant.requirements import (
            RequirementsNotFound,
            async_clear_install_history,
            async_process_requirements,
        )
        from homeassistant.util.package import is_installed
    except ImportError:
        return  # Home Assistant does it by itself when it is set up again

    def look() -> tuple[list[str], dict[str, str]]:
        """What it asks for, and all that there is, if some of it is not."""
        wanted = requirements(code)
        return wanted, {} if all(map(is_installed, wanted)) else _installed()

    wanted, before = await hass.async_add_executor_job(look)
    if not wanted:
        return
    async_clear_install_history(hass)  # or one that has failed once is not tried again
    try:
        await async_process_requirements(hass, domain, wanted, False)
    except RequirementsNotFound as err:
        raise ReloadError(
            f"{', '.join(err.requirements)} could not be installed, and the version before goes on"
        ) from err
    loaded = hass.data.setdefault(f"{DOMAIN}_packages", {})
    if old := await hass.async_add_executor_job(_outdated, domain, wanted, before, loaded):
        raise ReloadError(
            f"it needs another version of {', '.join(old)}, which is in use, and the version "
            "before goes on"
        )


def _outdated(
    domain: str, wanted: list[str], before: dict[str, str], loaded: dict[str, Any]
) -> list[str]:
    """Packages that it needs, and of which another version is loaded than there is now. That stays
    until the next restart, whoever imports it.

    ``before`` is what there was before some were installed. ``loaded`` is kept from one time to the
    next: by the package, the version that is loaded, and whom it has kept from being updated."""
    if not before and not loaded:
        return []
    now = _installed()
    for name, version in before.items():
        if now.get(name, version) != version and _is_loaded(name):
            loaded.setdefault(name, (version, set()))[1].add(domain)
    asked = {_plain(re.split(r"[^\w.-]", one.strip(), maxsplit=1)[0]) for one in wanted}
    return [name for name, (version, whose) in loaded.items()
            if now.get(name) != version and (domain in whose or name in asked)]  # fmt: skip


def _plain(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def _installed() -> dict[str, str]:
    """The packages that there are, by the names of their folders."""
    found: dict[str, str] = {}
    for folder in dict.fromkeys(sys.path):
        with contextlib.suppress(OSError):
            for one in Path(folder).glob("*.dist-info"):
                name, _, version = one.name.removesuffix(".dist-info").rpartition("-")
                found.setdefault(_plain(name), version)
    return found


def _is_loaded(name: str) -> bool:
    try:
        files = importlib.metadata.distribution(name).files or ()
    except importlib.metadata.PackageNotFoundError:
        return False
    return bool({f.parts[0].removesuffix(".py") for f in files} & sys.modules.keys())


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
    # There it would go on to find the old one, and not look at which packages the new one needs.
    with contextlib.suppress(Exception):
        from homeassistant.requirements import DATA_REQUIREMENTS_MANAGER

        known = hass.data[DATA_REQUIREMENTS_MANAGER].integrations_with_reqs
        if isinstance(known.get(domain), loader.Integration):
            del known[domain]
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
