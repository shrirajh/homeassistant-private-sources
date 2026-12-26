"""A Bluetooth device as extensions have them: listens to what it says, and connects to press it."""

import asyncio

from bleak import BleakClient, BleakScanner
from bleak.exc import BleakError
from bleak_retry_connector import BleakClientWithServiceCache, establish_connection
from homeassistant.components import bluetooth
from homeassistant.components.bluetooth.passive_update_processor import (
    PassiveBluetoothDataUpdate,
    PassiveBluetoothEntityKey,
    PassiveBluetoothProcessorCoordinator,
)
from homeassistant.components.sensor import SensorEntityDescription
from homeassistant.const import Platform
from homeassistant.core import SupportsResponse
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.device_registry import DeviceInfo

BUTTON = "0000beef-0000-1000-8000-00805f9b34fb"
SAYS = "0000feed-0000-1000-8000-00805f9b34fb"
MAKER = 0x0BEE


def understand(info: bluetooth.BluetoothServiceInfoBleak) -> PassiveBluetoothDataUpdate:
    count = PassiveBluetoothEntityKey("count", None)
    return PassiveBluetoothDataUpdate(
        devices={None: DeviceInfo(name=info.name, manufacturer="Beep")},
        entity_descriptions={count: SensorEntityDescription(key="count", state_class="total")},
        entity_names={count: "Count"},
        entity_data={count: info.manufacturer_data[MAKER][0]},
    )


async def async_setup_entry(hass, entry):
    address = entry.unique_id
    coordinator = entry.runtime_data = PassiveBluetoothProcessorCoordinator(
        hass, __import__("logging").getLogger(__name__), address=address,
        mode=bluetooth.BluetoothScanningMode.ACTIVE, update_method=understand,
    )  # fmt: skip
    await hass.config_entries.async_forward_entry_setups(entry, [Platform.SENSOR])
    entry.async_on_unload(coordinator.async_start())

    async def press(call):
        device = bluetooth.async_ble_device_from_address(hass, address, connectable=True)
        if device is None:
            raise HomeAssistantError("It is not in reach")
        said, ended = asyncio.Queue(), asyncio.Event()
        client = await establish_connection(
            BleakClientWithServiceCache, device, device.name, lambda _client: ended.set(),
            max_attempts=call.data.get("attempts", 2),
        )  # fmt: skip
        try:
            await client.start_notify(SAYS, lambda which, data: said.put_nowait((which.uuid, data)))
            characteristic = client.services.get_characteristic(BUTTON)
            await client.write_gatt_char(characteristic, bytearray(b"press"), response=True)
            who, data = await said.get()
            found = {
                "says": [who, data.hex()], "read": (await client.read_gatt_char(BUTTON)).decode(),
                "properties": characteristic.properties, "mtu": client.mtu_size,
                "kind": type(data).__name__, "connected": client.is_connected,
                "device": [type(device).__module__, device.name, device.address],
                "services": len(list(client.services)),
                "described": (
                    await client.read_gatt_descriptor(characteristic.descriptors[0].handle)
                ).decode(),
            }  # fmt: skip
            if call.data.get("until it leaves"):
                await ended.wait()
            else:
                await client.stop_notify(SAYS)
        finally:
            await client.disconnect()
        await ended.wait()
        return {**found, "after": client.is_connected}

    async def look(call):
        """What some do without Home Assistant's help."""
        found = await BleakScanner.find_device_by_address(address, timeout=5)
        async with BleakClient(address) as client:
            read = (await client.read_gatt_char(BUTTON)).decode()
        try:
            await BleakClient("00:00:00:00:00:99").connect()
        except BleakError as err:
            refused = str(err)
        return {"found": found and found.name, "read": read, "refused": refused}

    async def about(call):
        info = bluetooth.async_last_service_info(hass, address, connectable=True)
        return {
            "present": bluetooth.async_address_present(hass, address),
            "scanners": bluetooth.async_scanner_count(hass, connectable=True),
            "rssi": info.rssi, "uuids": info.service_uuids, "again": info.advertisement.local_name,
            "same": info.device.address == address,
            "there": [i.address for i in bluetooth.async_discovered_service_info(hass)],
            "available": coordinator.available,
        }  # fmt: skip

    for name, action in (("press", press), ("look", look), ("about", about)):
        hass.services.async_register(
            "beeper", name, action, supports_response=SupportsResponse.ONLY
        )
    return True


async def async_unload_entry(hass, entry):
    return await hass.config_entries.async_unload_platforms(entry, [Platform.SENSOR])
