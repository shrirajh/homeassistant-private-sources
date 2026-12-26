"""Bluetooth, for an extension that has no radio.

There is one Bluetooth stack in Home Assistant. It knows every adapter and every proxy in the house,
which of them hears a device best and has a connection to spare. So all of that stays where it is.

What is heard comes over as copies. To connect, the extension uses ``bleak`` as ever, directly or
through ``bleak_retry_connector``. That library has a backend for each operating system, and here it
gets one more, whose system is Home Assistant."""

from __future__ import annotations

import contextlib
from collections.abc import Callable
from typing import Any

# ---------------------------------------------------------------- in Home Assistant --


class Radio:
    def __init__(self, hass: Any) -> None:
        self._hass = hass

    def connection(self, address: str, timeout: float, pair: bool, gone: Any) -> Connection:
        return Connection(self._hass, address, timeout, pair, gone)

    def heard(self, connectable: bool) -> list:
        from homeassistant.components.bluetooth import async_discovered_service_info

        return list(async_discovered_service_info(self._hass, connectable))

    def scanner(self, heard: Any, service_uuids: list[str] | None) -> Any:
        import bleak  # whose classes the Bluetooth integration has replaced by its own

        return bleak.BleakScanner(detection_callback=heard, service_uuids=service_uuids)


class Connection:
    """To one device, by whichever way there is best."""

    def __init__(self, hass: Any, address: str, timeout: float, pair: bool, gone: Any) -> None:
        import bleak

        self._hass, self._address = hass, address
        self._client = bleak.BleakClient(
            address, disconnected_callback=lambda _client: gone(), timeout=timeout, pair=pair,
            # Whoever tries again does so at the other end.
            _is_retry_client=True,
        )  # fmt: skip

    async def async_connect(self, more: dict[str, Any]) -> list:
        if more.get("dangerous_use_bleak_cache"):
            more = {**more, "dangerous_use_bleak_cache": await self._is_cache_good()}
        await self._client.connect(**more)
        return [
            (s.handle, s.uuid, [
                (c.handle, c.uuid, list(c.properties), c.max_write_without_response_size,
                 [(d.handle, d.uuid) for d in c.descriptors])
                for c in s.characteristics])
            for s in self._client.services
        ]  # fmt: skip

    async def _is_cache_good(self) -> bool:
        """Of the local adapter's, this can only be found out next to it."""
        from bleak_retry_connector import _has_valid_services_in_cache
        from homeassistant.components.bluetooth import async_ble_device_from_address

        device = async_ble_device_from_address(self._hass, self._address, True)
        return device is not None and await _has_valid_services_in_cache(device)

    @property
    def mtu_size(self) -> int:
        return self._client.mtu_size

    async def async_do(self, what: str, *args: Any, **more: Any) -> Any:
        if what not in _OF_A_CLIENT:
            raise AttributeError(what)
        return await getattr(self._client, what)(*args, **more)

    async def async_notify(self, handle: int, heard: Any, more: dict[str, Any]) -> None:
        await self._client.start_notify(handle, lambda _which, data: heard(bytes(data)), **more)


_OF_A_CLIENT = frozenset(
    {"disconnect", "pair", "unpair", "clear_cache", "set_connection_params", "read_gatt_char",
     "write_gatt_char", "stop_notify", "read_gatt_descriptor", "write_gatt_descriptor"}
)  # fmt: skip


# ----------------------------------------------------------------- over the boundary --

#: What describes a device, or something it has said. By the names of the classes, for not every
#: Home Assistant has them loaded.
_HEARD = {
    "BLEDevice": lambda d: (d.address, d.name, _source_only(d.details)),
    "AdvertisementData": lambda a: (*a[:6], ()),
    "BluetoothServiceInfo": lambda i: (
        i.name, i.address, i.rssi, i.manufacturer_data, i.service_data, i.service_uuids, i.source,
    ),
    "BluetoothServiceInfoBleak": lambda i: (
        i.name, i.address, i.rssi, i.manufacturer_data, i.service_data, i.service_uuids, i.source,
        i.device, None, i.connectable, i.time, i.tx_power, i.raw,
    ),
}  # fmt: skip


def _source_only(details: Any) -> dict[str, Any]:
    """Of what the system calls a device. Its path would send libraries looking for a system
    that is not there."""
    if isinstance(details, dict) and "source" in details:
        return {"source": details["source"]}
    return {}


def is_heard(cls: type) -> bool:
    return cls.__name__ in _HEARD and cls.__module__.partition(".")[0] in ("bleak", "habluetooth")


def take_heard(value: Any, known: type) -> tuple:
    return _HEARD[known.__name__](value)


def make_heard(cls: type, *parts: Any) -> Any:
    return cls(*parts)


# --------------------------------------------------------------- in the extension's --


def give_a_backend(bleak: Any, radio: Callable[[], Any]) -> None:
    """To ``bleak``, as soon as it is loaded."""
    from bleak.backends.characteristic import BleakGATTCharacteristic
    from bleak.backends.client import BaseBleakClient
    from bleak.backends.descriptor import BleakGATTDescriptor
    from bleak.backends.device import BLEDevice
    from bleak.backends.scanner import BaseBleakScanner
    from bleak.backends.service import BleakGATTService, BleakGATTServiceCollection
    from bleak.exc import BleakError

    def services(found: list) -> BleakGATTServiceCollection:
        made = BleakGATTServiceCollection()
        for handle, uuid, characteristics in found:
            service = BleakGATTService(None, handle, uuid)
            made.add_service(service)
            for c_handle, c_uuid, properties, size, descriptors in characteristics:
                characteristic = BleakGATTCharacteristic(
                    None, c_handle, c_uuid, properties, lambda size=size: size, service
                )
                made.add_characteristic(characteristic)
                for d_handle, d_uuid in descriptors:
                    made.add_descriptor(BleakGATTDescriptor(None, d_handle, d_uuid, characteristic))
        return made

    class Client(BaseBleakClient):
        """One connection after another to the same device, as a client may be used."""

        def __init__(self, address_or_ble_device: BLEDevice | str, **kwargs: Any) -> None:
            super().__init__(address_or_ble_device, **kwargs)
            self._name = getattr(address_or_ble_device, "name", None) or self.address
            self._there: Any = None

        @property
        def name(self) -> str:
            return self._name

        @property
        def mtu_size(self) -> int:
            return self._connection().mtu_size

        @property
        def is_connected(self) -> bool:
            return self._there is not None and self.services is not None

        def _connection(self) -> Any:
            if self._there is None:
                raise BleakError("Not connected")
            return self._there

        async def connect(self, pair: bool, **kwargs: Any) -> None:
            def gone() -> None:
                if self._there is there:
                    was_connected, self._there, self.services = self.is_connected, None, None
                    if was_connected and self._disconnected_callback is not None:
                        self._disconnected_callback()

            gone._hass_callback = True
            self._there = there = radio().connection(self.address, self._timeout, pair, gone)
            try:
                found = await there.async_connect(kwargs)
            except BaseException:
                if self._there is there:
                    self._there = None
                raise
            if self._there is not there:
                raise BleakError("Disconnected while connecting")
            self.services = services(found)

        async def disconnect(self) -> None:
            if self._there is not None:
                await self._there.async_do("disconnect")

        async def pair(self, *args: Any, **kwargs: Any) -> None:
            await self._connection().async_do("pair", *args, **kwargs)

        async def unpair(self) -> None:
            await self._connection().async_do("unpair")

        async def clear_cache(self) -> bool:
            there = self._there or radio().connection(self.address, self._timeout, False, _nothing)
            return await there.async_do("clear_cache")

        async def set_connection_params(self, *args: int) -> None:
            await self._connection().async_do("set_connection_params", *args)

        async def read_gatt_char(self, characteristic: Any, **kwargs: Any) -> bytearray:
            kwargs = {k: v for k, v in kwargs.items() if v}  # empty ones are for other systems
            found = await self._connection().async_do(
                "read_gatt_char", characteristic.handle, **kwargs
            )
            return bytearray(found)

        async def write_gatt_char(self, characteristic: Any, data: Any, response: bool) -> None:
            await self._connection().async_do(
                "write_gatt_char", characteristic.handle, bytes(data), response
            )

        async def read_gatt_descriptor(self, descriptor: Any, **kwargs: Any) -> bytearray:
            kwargs = {k: v for k, v in kwargs.items() if v}
            found = await self._connection().async_do(
                "read_gatt_descriptor", descriptor.handle, **kwargs
            )
            return bytearray(found)

        async def write_gatt_descriptor(self, descriptor: Any, data: Any) -> None:
            await self._connection().async_do(
                "write_gatt_descriptor", descriptor.handle, bytes(data)
            )

        async def start_notify(self, characteristic: Any, callback: Any, **kwargs: Any) -> None:
            def heard(data: bytes) -> None:
                callback(bytearray(data))

            heard._hass_callback = True
            kwargs = {k: v for k, v in kwargs.items() if v}
            await self._connection().async_notify(characteristic.handle, heard, kwargs)

        async def stop_notify(self, characteristic: Any) -> None:
            await self._connection().async_do("stop_notify", characteristic.handle)

    class Scanner(BaseBleakScanner):
        """Home Assistant scans all the time. This listens in while it is started."""

        def __init__(self, detection_callback: Any, service_uuids: Any, *_args: Any,
                     **_kwargs: Any) -> None:  # fmt: skip
            super().__init__(detection_callback, service_uuids)
            self._there: Any = None

        async def start(self) -> None:
            self.seen_devices = {}

            def heard(device: BLEDevice, said: Any) -> None:
                if self.is_allowed_uuid(said.service_uuids):
                    same = self.create_or_update_device(
                        device.address, device.address, device.name, device.details, said
                    )
                    self.call_detection_callbacks(same, said)

            heard._hass_callback = True
            self._there = radio().scanner(heard, self._service_uuids)
            await self._there.start()

        async def stop(self) -> None:
            there, self._there = self._there, None
            if there is not None:
                await there.stop()

    class BleakScanner(bleak.BleakScanner):
        """Looking for something does not take its time here, for it is known what there is. Home
        Assistant's own scanner answers in the same way."""

        @classmethod
        async def discover(
            cls, timeout: float = 5.0, *, return_adv: bool = False, **_kwargs: Any
        ) -> Any:
            found = radio().heard(True)
            if return_adv:
                return {i.address: (i.device, i.advertisement) for i in found}
            return [i.device for i in found]

        @classmethod
        async def find_device_by_address(
            cls, device_identifier: str, timeout: float = 10.0, **_kwargs: Any
        ) -> BLEDevice | None:
            return next(
                (i.device for connectable in (True, False) for i in radio().heard(connectable)
                 if i.address == device_identifier), None,
            )  # fmt: skip

        @classmethod
        async def find_device_by_name(
            cls, name: str, timeout: float = 10.0, **_kwargs: Any
        ) -> BLEDevice | None:
            return await cls.find_device_by_filter(lambda _d, said: said.local_name == name)

        @classmethod
        async def find_device_by_filter(
            cls, filterfunc: Any, timeout: float = 10.0, **_kwargs: Any
        ) -> BLEDevice | None:
            return next(
                (i.device for i in radio().heard(False) if filterfunc(i.device, i.advertisement)),
                None,
            )

    def _nothing() -> None: ...

    _nothing._hass_callback = True
    bleak.get_platform_client_backend_type = lambda: (Client, "home-assistant")
    bleak.get_platform_scanner_backend_type = lambda: (Scanner, "home-assistant")

    BleakScanner.__module__, BleakScanner.__qualname__ = "bleak", "BleakScanner"
    bleak.BleakScanner = BleakScanner

    # Which Home Assistant's own client has, and the libraries look for.
    async def clear_cache(self: Any) -> bool:
        return await self._backend.clear_cache()

    async def set_connection_params(self: Any, *args: int) -> None:
        await self._backend.set_connection_params(*args)

    bleak.BleakClient.clear_cache = clear_cache
    bleak.BleakClient.set_connection_params = set_connection_params
    with contextlib.suppress(AttributeError):
        bleak.BleakClient.__init__.__kwdefaults__["timeout"] = 10.0  # as Home Assistant has it
