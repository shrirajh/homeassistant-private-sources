"""Whoever is in the house may be let in without a password. An extension is in the house as well."""

from __future__ import annotations

import ipaddress
import sys

import pytest

pytest.importorskip("homeassistant")

from types import SimpleNamespace

from homeassistant.auth import auth_manager_from_config
from homeassistant.auth.providers.trusted_networks import InvalidAuthError

from conftest import HELPER

sys.path.insert(0, str(HELPER.parent))
from psm_reloader import signin

CODE, DOMAIN = "extension", "shaker"
HERE = "192.168.1.5"


@pytest.fixture
async def provider(hass, monkeypatch):
    hass.auth = await auth_manager_from_config(
        hass,
        [{"type": "trusted_networks", "trusted_networks": [
            ipaddress.ip_network("192.168.1.0/24"), ipaddress.ip_network("127.0.0.0/8")]}],
        [],
    )  # fmt: skip
    hass.http = SimpleNamespace(trusted_proxies=[])
    monkeypatch.setattr(signin, "own_addresses", lambda: [HERE])
    await signin.async_guard(hass)
    [found] = hass.auth.auth_providers
    return found


@pytest.mark.parametrize(
    ("address", "headers", "is_let_in"),
    [
        ("192.168.1.20", {}, True),
        ("192.168.1.20", {"X-Forwarded-For": "192.168.1.20"}, True),
        # A screen on the wall that is this machine's own has no proxy in between.
        ("127.0.0.1", {}, True),
        (HERE, {}, True),
        # And this is somebody who is here, and goes there by another server in the house.
        ("127.0.0.1", {"X-Forwarded-For": "127.0.0.1"}, False),
        (HERE, {"X-Forwarded-For": HERE}, False),
        (HERE, {"Forwarded": f"for={HERE}"}, False),
        (HERE, {"X-Real-IP": HERE}, False),
        ("198.51.100.7", {}, False),
    ],
)
async def test_this_machine_needs_a_password(provider, monkeypatch, address, headers, is_let_in):
    try:
        from homeassistant.helpers import http
    except ImportError:
        from homeassistant.components import http
    token = http.current_request.set(SimpleNamespace(headers=headers))
    try:
        provider.async_validate_access(ipaddress.ip_address(address))
        assert is_let_in
    except InvalidAuthError:
        assert not is_let_in
    finally:
        http.current_request.reset(token)
