"""Private Source Manager helper: apply updates to custom integrations without restarting Home
Assistant.

The Private Source Manager add-on writes an integration's new files into custom_components and then
asks this helper, over an admin-only websocket command, to reload it: unload its config entries,
forget the old code (Python modules, the loader's caches and cached translations), and set the
entries up again, which imports the new code.

For integrations whose repository opts in (psm.json: {"hot_reload": true}), as everything they start
must be undone by unloading their config entries. If any step fails the helper says so and a restart
does the rest. And for all those that run in a process of their own (see isolation), for with the
process everything is gone that they have started. Those processes are this helper's to run.

It also watches for freezes, and writes down which integration was running (see freeze.py), and has
Home Assistant trust the certificate authorities that the add-on keeps (see certificates.py)."""

from __future__ import annotations

import asyncio
import contextlib
import importlib
import logging
import shutil
import sys
from pathlib import Path
from typing import TYPE_CHECKING, Any

import voluptuous as vol
from homeassistant import loader
from homeassistant.components import persistent_notification, websocket_api
from homeassistant.config_entries import ConfigEntry, ConfigEntryState
from homeassistant.const import EVENT_HOMEASSISTANT_STOP
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.translation import async_invalidate_translations

from .certificates import FOLDER as CERTIFICATES
from .certificates import async_apply as async_apply_certificates
from .certificates import authorities
from .certificates import environment as certificates_for
from .freeze import FreezeWatch, unfinished

if TYPE_CHECKING:
    from homeassistant.helpers.typing import ConfigType

    from .isolation.manager import Manager

DOMAIN = "psm_reloader"
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)
VERSION = "1.3.0"  # keep in step with manifest.json; the add-on compares it with the copy it ships

FREEZES = "psm_freezes"  # in the configuration directory

_LOGGER = logging.getLogger(__name__)


class ReloadError(Exception):
    """The integration could not be reloaded in place; a restart is needed."""


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Before any integration that runs in a process of its own, for they all depend on this."""
    for command in (ws_info, ws_reload, ws_stop, ws_certificates, ws_release_from_hacs,
                    ws_machines, ws_pair, ws_forget_machine):  # fmt: skip
        websocket_api.async_register_command(hass, command)
    state = hass.data.setdefault(DOMAIN, {})
    state.update(lock=asyncio.Lock(), manager=None)
    try:
        from .isolation.manager import Manager
    except ImportError:
        _LOGGER.exception("Extensions cannot run in processes of their own")
        return True
    folder = Path(hass.config.path(CERTIFICATES))
    state["manager"] = manager = Manager(
        hass, lambda room: certificates_for(folder, room), lambda: authorities(folder)
    )
    await manager.async_load()
    _serve_agent(hass)
    return True


def _serve_agent(hass: HomeAssistant) -> None:
    """What another machine runs. Whoever starts it there has its checksum from the add-on."""
    if hass.http is None:
        return
    from aiohttp import web
    from homeassistant.components.http import HomeAssistantView

    from .isolation.agent import make_bundle
    from .isolation.manager import AGENT_PATH

    class AgentView(HomeAssistantView):
        url, name, requires_auth = AGENT_PATH, "api:psm_reloader:agent", False

        async def get(self, request: web.Request) -> web.Response:
            body = await hass.async_add_executor_job(make_bundle)
            return web.Response(body=body, content_type="application/zip")

    hass.http.register_view(AgentView())


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    # Before anything else in here: others are starting too, and may want to connect.
    await _trust(hass)
    hass.data[DOMAIN]["active"] = True
    await _watch_for_freezes(hass, entry)
    return True


async def _trust(hass: HomeAssistant) -> list[str]:
    """Here, and in the processes of extensions."""
    trusted = await async_apply_certificates(hass, DOMAIN)
    if hass.data[DOMAIN]["manager"] is not None:
        from .isolation.host import async_trust

        async_trust(list(trusted.values()))
    return list(trusted)


async def _watch_for_freezes(hass: HomeAssistant, entry: ConfigEntry) -> None:
    folder = Path(hass.config.path(FREEZES))
    for name, summary in await hass.async_add_executor_job(unfinished, folder):
        persistent_notification.async_create(
            hass,
            f"{summary}\n\nIt did not recover before Home Assistant was started again. "
            f"The full report is in `{FREEZES}/{name}`.",
            title="Home Assistant froze",
            notification_id=f"{DOMAIN}_{name}",
        )

    watch = FreezeWatch(hass.loop, folder)
    watch.start()
    entry.async_on_unload(watch.stop)

    @callback
    def _stopping(_event: Event) -> None:
        watch.stop()  # the loop is about to end, which is not a freeze

    entry.async_on_unload(hass.bus.async_listen(EVENT_HOMEASSISTANT_STOP, _stopping))


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    # Websocket commands can't be unregistered; they refuse while inactive.
    hass.data.get(DOMAIN, {})["active"] = False
    return True


@websocket_api.websocket_command({vol.Required("type"): "psm_reloader/info"})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_info(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    state = hass.data.get(DOMAIN, {})
    manager: Manager | None = state.get("manager")
    connection.send_result(
        msg["id"],
        {
            "version": VERSION,
            "active": bool(state.get("active")),
            "isolated": await manager.async_about() if manager else {},
        },
    )


@websocket_api.websocket_command(
    {vol.Required("type"): "psm_reloader/reload", vol.Required("domain"): str}
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_reload(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    state = hass.data.get(DOMAIN, {})
    if not state.get("active"):
        connection.send_error(
            msg["id"], "not_active", "the Private Source Manager helper is not set up"
        )
        return
    async with state["lock"]:  # one reload at a time
        try:
            result = await async_reload_integration(hass, msg["domain"])
        except ReloadError as err:
            _LOGGER.warning("Could not reload %s in place: %s", msg["domain"], err)
            connection.send_error(msg["id"], "restart_required", str(err))
            return
    _LOGGER.info("Reloaded %s (%s) without a restart", result["domain"], result["version"])
    connection.send_result(msg["id"], result)


@websocket_api.websocket_command({vol.Required("type"): "psm_reloader/certificates"})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_certificates(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Trust what the add-on keeps now, and say which of them are."""
    connection.send_result(msg["id"], {"trusted": await _trust(hass)})


@websocket_api.websocket_command(
    {vol.Required("type"): "psm_reloader/stop", vol.Required("domain"): str}
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_stop(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """End the process of an integration that is not there any more."""
    if (manager := hass.data[DOMAIN].get("manager")) is not None:
        await manager.async_drop(msg["domain"])
    connection.send_result(msg["id"])


@websocket_api.websocket_command({vol.Required("type"): "psm_reloader/machines"})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_machines(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Other machines that extensions can run on."""
    if (manager := hass.data[DOMAIN]["manager"]) is None:
        connection.send_error(msg["id"], "not_possible", "extensions cannot run on their own here")
        return
    connection.send_result(msg["id"], await manager.async_machines())


@websocket_api.websocket_command(
    {vol.Required("type"): "psm_reloader/pair", vol.Required("name"): str,
     vol.Required("address"): str, vol.Required("port"): int, vol.Required("code"): str}
)  # fmt: skip
@websocket_api.require_admin
@websocket_api.async_response
async def ws_pair(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    from .isolation.machines import MachineError

    machines = hass.data[DOMAIN]["manager"].machines
    try:
        about = await hass.async_add_executor_job(
            machines.pair, msg["name"], msg["address"], msg["port"], msg["code"]
        )
    except MachineError as err:
        connection.send_error(msg["id"], "not_paired", str(err))
        return
    connection.send_result(msg["id"], about)


@websocket_api.websocket_command(
    {vol.Required("type"): "psm_reloader/forget_machine", vol.Required("name"): str}
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_forget_machine(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    from .isolation.machines import MachineError

    with contextlib.suppress(MachineError):
        machines = hass.data[DOMAIN]["manager"].machines
        await hass.async_add_executor_job(machines.forget, msg["name"])
    connection.send_result(msg["id"])


@websocket_api.websocket_command(
    {vol.Required("type"): "psm_reloader/release_from_hacs", vol.Required("repository"): str}
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_release_from_hacs(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """HACS is to forget that it has installed something, now that the add-on manages it."""
    released = await async_release_from_hacs(hass, msg["repository"])
    connection.send_result(msg["id"], {"released": released})


async def async_release_from_hacs(hass: HomeAssistant, ident: str) -> bool:
    """What HACS does itself when it removes something, but for deleting the files."""
    if (hacs := hass.data.get("hacs")) is None:
        return False
    repository = hacs.repositories.get_by_id(ident)
    if repository is None:
        return False
    data = repository.data
    data.installed, data.installed_version, data.installed_commit = False, None, None
    data.selected_tag = None
    hacs.async_dispatch(
        "hacs_dispatch_repository",
        {"id": 1337, "action": "uninstall", "repository": data.full_name,
         "repository_id": data.id},
    )  # fmt: skip
    await repository.async_remove_entity_device()
    await hacs.data.async_write()
    _LOGGER.info("HACS has let go of %s", data.full_name)
    return True


async def async_reload_integration(hass: HomeAssistant, domain: str) -> dict[str, Any]:
    """Unload a custom integration's config entries, forget its code, set the entries up again."""
    if domain == DOMAIN or not domain.isidentifier():
        raise ReloadError(f"{domain!r} can't be reloaded")
    try:
        integration = await loader.async_get_integration(hass, domain)
    except loader.IntegrationNotFound:
        _forget(
            hass, domain
        )  # newly installed: rescan custom_components, which was read at startup
        try:
            integration = await loader.async_get_integration(hass, domain)
        except loader.IntegrationNotFound as err:
            raise ReloadError(f"{domain} isn't installed") from err
    if integration.is_built_in:
        raise ReloadError(f"{domain} is part of Home Assistant itself")
    if (entries := await _renew_isolated(hass, domain)) is not None:
        _check([e.title for e in entries if e.state is ConfigEntryState.SETUP_ERROR])
        new = await loader.async_get_integration(hass, domain)
        return {
            "domain": domain, "version": str(new.version) if new.version else None,
            "entries": len(entries), "isolated": True,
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
    _forget(hass, domain)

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
        raise ReloadError(
            f"the new code is loaded, but {', '.join(failed)} failed to set up (see the log)"
        )


async def _renew_isolated(hass: HomeAssistant, domain: str) -> list[ConfigEntry] | None:
    """If it runs in a process of its own, give it another one."""
    if (manager := hass.data.get(DOMAIN, {}).get("manager")) is None:
        return None
    from .isolation.manager import NeedsRestartError

    try:
        return await manager.async_renew(domain, lambda: _forget(hass, domain))
    except NeedsRestartError as err:
        raise ReloadError(str(err)) from err


def _drop_bytecode(path: Path) -> None:
    """Stale .pyc files could shadow new sources written within the same second."""
    for cache in path.rglob("__pycache__"):
        shutil.rmtree(cache, ignore_errors=True)


@callback
def _forget(hass: HomeAssistant, domain: str) -> None:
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
    async_invalidate_translations(hass, {domain})
    # Without this, setting the entries up again would skip the integration's own async_setup.
    if domain in hass.config.components:
        hass.config.components.remove(domain)  # (it refuses discard)
    # Of a platform that is listed there it would think that importing it takes no time, and do that
    # on the loop. It refuses to take those off, so this goes past it.
    for name in [n for n in hass.config.components if n.startswith(domain + ".")]:
        set.discard(hass.config.components, name)
