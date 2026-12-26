from __future__ import annotations

import os
from dataclasses import dataclass

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import UnitOfTemperature
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity


@dataclass(frozen=True, kw_only=True)
class Described(SensorEntityDescription):
    value: object = None


class Count(CoordinatorEntity, SensorEntity):
    _attr_has_entity_name = True
    entity_description = Described(
        key="count",
        name="Count",
        value=lambda data: data["count"],
        state_class=SensorStateClass.MEASUREMENT,
    )

    def __init__(self, coordinator):
        super().__init__(coordinator)
        self._attr_unique_id = "count"
        self._attr_device_info = DeviceInfo(identifiers={("shaker", "one")})

    @property
    def native_value(self):
        return self.entity_description.value(self.coordinator.data)

    @property
    def extra_state_attributes(self):
        return {"pid": os.getpid(), "id": self.entity_id}


class Warm(SensorEntity):
    _attr_name = "Warm"
    _attr_unique_id = "warm"
    _attr_should_poll = False
    _attr_device_class = SensorDeviceClass.TEMPERATURE
    _attr_native_unit_of_measurement = UnitOfTemperature.FAHRENHEIT
    _attr_native_value = 212


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities(make(entry.runtime_data) for make in (Count, lambda _c: Warm()))
