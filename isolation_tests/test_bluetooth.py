"""An extension for a Bluetooth device. The radio is made up, and all above it is the real thing:
Home Assistant's Bluetooth integration, ``bleak`` and ``bleak_retry_connector``."""

from __future__ import annotations

import asyncio
import json
import time
from unittest.mock import AsyncMock

import pytest

pytest.importorskip("homeassistant")
pytest.importorskip("habluetooth")

from bleak.backends.characteristic import BleakGATTCharacteristic
from bleak.backends.client import BaseBleakClient
from bleak.backends.descriptor import BleakGATTDescriptor
from bleak.backends.service import BleakGATTService, BleakGATTServiceCollection
from habluetooth import BaseHaRemoteScanner, HaBluetoothConnector
from homeassistant.components import bluetooth
from homeassistant.exceptions import HomeAssistantError
from homeassistant.setup import async_setup_component

from conftest import until

pytestmark = pytest.mark.asyncio
CODE = DOMAIN = "beeper"
ADDRESS = "11:22:33:44:55:66"
BUTTON, SAYS = (f"0000{n}-0000-1000-8000-00805f9b34fb" for n in ("beef", "feed"))


class Beeper(BaseBleakClient):
    """The device, from the side of whoever is connected to it."""

    did: list = []
    fails = 0
    leaves = False
    mtu_size = 185
    is_connected = False

    async def connect(self, pair, **kwargs):
        self.did.append("connect")
        if type(self).fails:
            type(self).fails -= 1
            raise TimeoutError("too far away")
        self.services = made = BleakGATTServiceCollection()
        service = BleakGATTService(None, 1, "0000babe-0000-1000-8000-00805f9b34fb")
        made.add_service(service)
        for handle, uuid, properties in ((2, BUTTON, ["read", "write"]), (5, SAYS, ["notify"])):
            one = BleakGATTCharacteristic(None, handle, uuid, properties, lambda: 182, service)
            made.add_characteristic(one)
        made.add_descriptor(
            BleakGATTDescriptor(
                None, 3, "00002901-0000-1000-8000-00805f9b34fb", made.get_characteristic(2)
            )
        )
        self.is_connected, self.heard = True, None

    async def disconnect(self):
        self.did.append("disconnect")
        self._gone()

    def _gone(self):
        if self.is_connected:
            self.is_connected = False
            if self._disconnected_callback:
                self._disconnected_callback()

    async def pair(self, *args, **kwargs): ...
    async def unpair(self): ...

    async def read_gatt_char(self, characteristic, **kwargs):
        return bytearray(b"ready")

    async def read_gatt_descriptor(self, descriptor, **kwargs):
        if self.leaves:
            asyncio.get_running_loop().call_soon(self._gone)
        return bytearray(b"a button")

    async def write_gatt_char(self, characteristic, data, response):
        self.did.append((characteristic.uuid[4:8], bytes(data), response))
        self.heard(bytearray(b"\x01\x02"))

    async def write_gatt_descriptor(self, descriptor, data): ...

    async def start_notify(self, characteristic, callback, **kwargs):
        self.heard = callback

    async def stop_notify(self, characteristic):
        self.did.append("stop")


@pytest.fixture
async def radio(hass, extension, monkeypatch):
    """A proxy somewhere in the house, that hears a device and can connect to it."""
    Beeper.did, Beeper.fails, Beeper.leaves = [], 0, False
    # No real adapters are looked for, which would want USB, and that a web server.
    hass.config.components.add("usb")
    monkeypatch.setattr(bluetooth, "_async_start_adapter_discovery", AsyncMock())
    assert await async_setup_component(hass, "bluetooth", {})
    connector = HaBluetoothConnector(Beeper, "AA:AA:AA:AA:AA:AA", lambda: True)
    scanner = BaseHaRemoteScanner("AA:AA:AA:AA:AA:AA", "proxy", connector, True)
    stop = [scanner.async_setup(), bluetooth.async_register_scanner(hass, scanner)]

    def say(count: int, name: str = "Beeper 1", address: str = ADDRESS) -> None:
        scanner._async_on_advertisement(
            address, -60, name, [BUTTON], {}, {0x0BEE: bytes([count])}, None, {}, time.monotonic()
        )

    yield say
    for one in stop:
        one()


async def ask(hass, action: str, **data) -> dict:
    return await hass.services.async_call(DOMAIN, action, data, blocking=True, return_response=True)


@pytest.fixture
async def beeper(hass, radio):
    """Found by Home Assistant, and added on the page."""
    radio(7)
    await until(lambda: hass.config_entries.flow.async_progress_by_handler(DOMAIN))
    [flow] = hass.config_entries.flow.async_progress_by_handler(DOMAIN)
    assert flow["context"]["title_placeholders"] == {"name": "Beeper 1"}
    made = await hass.config_entries.flow.async_configure(flow["flow_id"], {})
    await hass.async_block_till_done()
    assert (made["type"], made["result"].unique_id) == ("create_entry", ADDRESS)
    return radio


def count(hass) -> str | None:
    return next((s.state for s in hass.states.async_all("sensor") if "count" in s.entity_id), None)


async def test_what_it_says_is_heard(hass, beeper) -> None:
    await until(lambda: count(hass) == "7")
    beeper(8)
    await until(lambda: count(hass) == "8")
    assert await ask(hass, "about") == {
        "present": True, "scanners": 1, "rssi": -60, "uuids": [BUTTON], "again": "Beeper 1",
        "same": True, "there": [ADDRESS], "available": True,
    }  # fmt: skip


async def test_what_it_said_last_is_known_after_a_restart(
    hass, beeper, extension, tmp_path
) -> None:
    await until(lambda: count(hass) == "7")
    hass.bus.async_fire("homeassistant_stop")
    saved = tmp_path / ".storage" / "beeper.passive_update_processor"
    await until(saved.exists)
    [entry] = hass.config_entries.async_entries(DOMAIN)
    kept = json.loads(saved.read_text())["data"][entry.entry_id]["sensor"]
    assert kept["entity_data"] == {"count___": 7}
    assert hass.data["passive_update_processor"].coordinators == set(), "nobody else waits for it"

    bluetooth.async_clear_advertisement_history(hass, ADDRESS)
    await extension.async_renew()
    state = next(s for s in hass.states.async_all("sensor") if "count" in s.entity_id)
    assert state.state == "unavailable" and "restored" not in state.attributes


async def test_it_connects_through_home_assistant(hass, beeper) -> None:
    found = await ask(hass, "press")
    assert found == {
        "says": [SAYS, "0102"], "read": "ready", "properties": ["read", "write"], "mtu": 185,
        "kind": "bytearray", "connected": True, "services": 1, "described": "a button",
        "device": ["bleak.backends.device", "Beeper 1", ADDRESS], "after": False,
    }  # fmt: skip
    assert Beeper.did == ["connect", ("beef", b"press", True), "stop", "disconnect"]


async def test_a_device_that_leaves_is_missed_there(hass, beeper) -> None:
    Beeper.leaves = True
    found = await ask(hass, "press", **{"until it leaves": True})
    assert found["after"] is False


async def test_trying_again_is_up_to_the_extension(hass, beeper) -> None:
    Beeper.fails = 1
    assert (await ask(hass, "press"))["read"] == "ready"
    assert Beeper.did[:2] == ["connect", "connect"]
    Beeper.fails = 9
    with pytest.raises((HomeAssistantError, Exception), match="Beeper 1"):
        await ask(hass, "press", attempts=1)


async def test_the_library_by_itself_works_as_well(hass, beeper) -> None:
    found = await ask(hass, "look")
    assert (found["found"], found["read"]) == ("Beeper 1", "ready")
    assert "00:00:00:00:00:99" in found["refused"]


async def test_one_is_picked_from_a_list(hass, radio) -> None:
    radio(1, name="Other", address="22:22:22:22:22:22")
    form = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    assert form["data_schema"]({"address": "22:22:22:22:22:22"})
    made = await hass.config_entries.flow.async_configure(
        form["flow_id"], {"address": "22:22:22:22:22:22"}
    )
    assert made["title"] == "Other"
