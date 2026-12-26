"""What an extension may do, as the user has it, in terms of what keeps it from the rest.

``access`` is what the add-on writes down: ``{"permissions": [...], "devices": [...]}``. What is not
said there is as for an ordinary extension: it uses Home Assistant as extensions do, and stays away
from credentials, from the Supervisor, and from the machine underneath."""

from __future__ import annotations

import os
from typing import Any, Final

from . import confine
from .link import Policy

#: By the names the add-on knows them by.
DEVICES: Final = {
    "serial": ("tty[A-Z]*", "serial"),
    "cameras": ("video*", "media*"),
    "gpu": ("dri",),
    "audio": ("snd",),
    "pins": ("gpiochip*", "i2c-*", "spidev*"),
    "usb": ("bus/usb", "hidraw*", "usb"),
}
_ORDINARY_DEVICES: Final = ("serial", "cameras", "gpu", "audio", "pins")

#: With one of these there is a way to everything, whatever else is kept from it.
_SUPERVISOR: Final = ("homeassistant.components.hassio", "homeassistant.components.backup")
_ACCOUNTS: Final = (
    "homeassistant.auth", "homeassistant.components.auth", "homeassistant.components.onboarding",
    "homeassistant.components.cloud",
)  # fmt: skip
_COMMANDS: Final = frozenset({"shell_command", "python_script"})


def _has(access: dict[str, Any], permission: str) -> bool:
    return permission in access.get("permissions", ())


def policy(access: dict[str, Any]) -> Policy:
    """At the boundary to Home Assistant."""
    without: list[str] = []
    refused: set[str] = set()
    if not _has(access, "supervisor"):
        without += _SUPERVISOR
        refused |= {"hassio", "backup"}
    if not _has(access, "accounts"):
        without += _ACCOUNTS
    if not _has(access, "commands"):
        refused |= _COMMANDS
    return Policy(
        modules=("homeassistant", "voluptuous", "probatio"),
        without=tuple(without),
        patch=_has(access, "core"),
        refused_services=frozenset(refused),
        # Who there is, and not how they sign in.
        only={} if _has(access, "accounts") else {
            "AuthManager": frozenset({"async_get_user", "async_get_users"})},
        hidden=frozenset() if _has(access, "accounts") else frozenset(
            {"User.credentials", "User.refresh_tokens"}),
    )  # fmt: skip


def data_of_others(access: dict[str, Any]) -> tuple[str, ...]:
    """Entries of ``hass.data`` that lead to what it has no permission for."""
    refused: tuple[str, ...] = ()
    if not _has(access, "supervisor"):
        refused += ("hassio", "backup")
    if not _has(access, "accounts"):
        refused += ("auth", "cloud", "onboarding")
    return refused


def remote(access: dict[str, Any]) -> tuple[str, ...]:
    """Modules whose functions run in Home Assistant, though its own would do for most: for one
    that looks into Home Assistant's TLS context, rather than having one."""
    return ("homeassistant.util.ssl",) if _has(access, "core") else ()


def environment(access: dict[str, Any]) -> dict[str, str]:
    if not _has(access, "supervisor"):
        return {}
    return {k: os.environ[k] for k in ("SUPERVISOR_TOKEN", "HASSIO_TOKEN") if k in os.environ}


def limits(access: dict[str, Any], config: str, domain: str, own: str) -> dict[str, list[str]]:
    """By the system. Looks at files, so not on the loop."""
    found = confine.usual(config, domain, own)
    groups = access.get("devices", _ORDINARY_DEVICES)
    found["devices"] = [p for group in groups for p in DEVICES.get(group, ())]
    secrets, orders = found.pop("secrets"), found.pop("orders")
    if not _has(access, "secrets"):
        found["hidden"] += secrets
    if not _has(access, "configuration"):
        found["readonly"] += orders
    if _has(access, "dbus") or _has(access, "bluetooth_adapter"):
        found["hidden"].remove("/run/dbus")
    if _has(access, "raw_network") or _has(access, "bluetooth_adapter"):
        found["keep"].append("net_raw")
    if _has(access, "bluetooth_adapter"):
        found["keep"].append("net_admin")
    return found
