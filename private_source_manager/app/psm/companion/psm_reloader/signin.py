"""Home Assistant can let whoever is in the house sign in without a password. An extension is in the
house as well, and would sign in as its owner.

Its process cannot connect to Home Assistant's web server (isolation/network.py). It could still go
there by way of another server in the house that passes everything on, and then Home Assistant takes
it for this machine. So whoever comes from this machine by such a way needs a password."""

from __future__ import annotations

import ipaddress
import logging
from typing import Any

from homeassistant.core import HomeAssistant

from .isolation.network import own_addresses

_LOGGER = logging.getLogger(__name__)
_PASSED_ON = ("X-Forwarded-For", "Forwarded", "X-Real-IP")


def _is_passed_on() -> bool:
    try:
        from homeassistant.helpers.http import current_request
    except ImportError:
        from homeassistant.components.http import current_request
    request = current_request.get()
    return request is not None and any(name in request.headers for name in _PASSED_ON)


async def async_guard(hass: HomeAssistant) -> None:
    for provider in getattr(getattr(hass, "auth", None), "auth_providers", ()):
        if provider.type == "trusted_networks":
            own = await hass.async_add_executor_job(own_addresses)
            _guard(provider, frozenset(map(ipaddress.ip_address, own)))


def _guard(provider: Any, own: frozenset[Any]) -> None:
    from homeassistant.auth.providers.trusted_networks import InvalidAuthError

    # Of another helper, which was there before this one.
    before = provider.async_validate_access
    before = getattr(before, "_psm_before", before)

    def async_validate_access(ip_addr: Any) -> None:
        if (ip_addr in own or ip_addr.is_loopback) and _is_passed_on():
            raise InvalidAuthError("This machine has to sign in with a password")
        before(ip_addr)

    async_validate_access._psm_before = before
    provider.async_validate_access = async_validate_access
