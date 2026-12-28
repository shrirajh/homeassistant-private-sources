"""What the add-on asks of the helper, over Home Assistant's own connection for its pages.

Each command loads what it needs when it is asked. So one whose part does not work says so, and the
others are there."""

from __future__ import annotations

import contextlib
import importlib.metadata
import logging
import re
from pathlib import Path
from typing import TYPE_CHECKING, Any

import voluptuous as vol
from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback

from .const import DOMAIN, VERSION
from .isolation.parts import MEANS, missing
from .isolation.stand_in import all_inside
from .trust import async_trust

if TYPE_CHECKING:
    from .isolation.manager import Manager

_LOGGER = logging.getLogger(__name__)


@callback
def async_register(hass: HomeAssistant) -> None:
    for command in (ws_info, ws_choices, ws_history, ws_reload, ws_renew, ws_stop, ws_certificates,
                    ws_release_from_hacs, ws_machines, ws_pair, ws_forget_machine,
                    ws_usage, ws_errors, ws_packages):  # fmt: skip
        websocket_api.async_register_command(hass, command)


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
            "missing": {n: {"means": MEANS.get(n, n), "why": w} for n, w in missing.items()},
            "inside": sorted(
                await hass.async_add_executor_job(all_inside, Path(hass.config.config_dir))
            ),
            "isolated": await manager.async_about() if manager else {},
            "review": _review(),
        },
    )


@websocket_api.websocket_command(
    {vol.Required("type"): "psm_reloader/usage", vol.Optional("disk", default=False): bool}
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_usage(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """What each extension takes of the machine. The add-on asks this every few minutes."""
    manager: Manager | None = hass.data.get(DOMAIN, {}).get("manager")
    connection.send_result(msg["id"], await manager.async_usage(msg["disk"]) if manager else None)


@websocket_api.websocket_command({vol.Required("type"): "psm_reloader/errors"})
@websocket_api.require_admin
@callback
def ws_errors(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """What extensions have logged as an error since Home Assistant or the helper was started."""
    from homeassistant.const import __version__

    found = hass.data.get(DOMAIN, {}).get("errors")
    said = {"home_assistant": __version__, "helper": VERSION}
    connection.send_result(msg["id"], said | {"errors": found.about()} if found else None)


@websocket_api.websocket_command({vol.Required("type"): "psm_reloader/packages"})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_packages(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """The Python packages that Home Assistant has. An extension gets these and no others of them,
    so whoever reads what comes along with one has to know."""

    def find() -> dict[str, str]:
        found = {}
        for one in importlib.metadata.distributions():
            with contextlib.suppress(KeyError, TypeError):
                name = re.sub(r"[-_.]+", "-", one.metadata["Name"]).lower()
                found.setdefault(name, one.version)  # the first one is the one that is imported
        return found

    connection.send_result(msg["id"], await hass.async_add_executor_job(find))


def _review() -> dict[str, Any] | None:
    """How the list of what extensions may use fits this Home Assistant. None before one of them
    has been started."""
    from .isolation.compared import about

    if not about:
        return None
    changed = about["changed"]
    return {
        **{k: about[k] for k in ("home_assistant", "made_for", "known")},
        "gone": len(about["gone"]),
        "changed": None if changed is None else len(changed),
    }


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
        from .reload import ReloadError, async_reload_integration

        try:
            result = await async_reload_integration(hass, msg["domain"])
        except ReloadError as err:
            _LOGGER.warning("Could not reload %s in place: %s", msg["domain"], err)
            connection.send_error(msg["id"], err.code, str(err))
            return
    _LOGGER.info("Reloaded %s (%s) without a restart", result["domain"], result["version"])
    connection.send_result(msg["id"], result)


@websocket_api.websocket_command({vol.Required("type"): "psm_reloader/renew"})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_renew(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Have the newer helper that lies ready take over now."""
    from .renew import RenewError, async_renew

    async with hass.data[DOMAIN]["lock"]:
        try:
            await async_renew(hass)
        except RenewError as err:
            connection.send_error(msg["id"], "restart_required", str(err))
            return
    connection.send_result(msg["id"])


@websocket_api.websocket_command({vol.Required("type"): "psm_reloader/choices"})
@websocket_api.require_admin
@callback
def ws_choices(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """The entities there are, and by what somebody can choose some of them."""
    from .isolation.sight import choices

    connection.send_result(msg["id"], choices(hass))


@websocket_api.websocket_command({vol.Required("type"): "psm_reloader/history"})
@websocket_api.require_admin
@callback
def ws_history(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """When what an extension may do has changed, and by whom."""
    manager: Manager | None = hass.data[DOMAIN].get("manager")
    history = manager.history if manager is not None else None
    connection.send_result(msg["id"], history.events() if history is not None else [])


@websocket_api.websocket_command({vol.Required("type"): "psm_reloader/certificates"})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_certificates(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Trust what the add-on keeps now, and say which of them are."""
    connection.send_result(msg["id"], {"trusted": await async_trust(hass)})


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
    """HACS or the Marketplace is to forget that it has installed something, now that the add-on
    manages it."""
    from .hacs import async_release_from_hacs

    released = await async_release_from_hacs(hass, msg["repository"])
    connection.send_result(msg["id"], {"released": released})
