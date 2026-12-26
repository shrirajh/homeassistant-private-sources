from homeassistant.components.bluetooth.passive_update_processor import (
    PassiveBluetoothDataProcessor,
    PassiveBluetoothProcessorEntity,
)
from homeassistant.components.sensor import SensorEntity, SensorEntityDescription


async def async_setup_entry(hass, entry, async_add_entities):
    processor = PassiveBluetoothDataProcessor(lambda update: update)
    entry.async_on_unload(processor.async_add_entities_listener(Beeps, async_add_entities))
    entry.async_on_unload(
        entry.runtime_data.async_register_processor(processor, SensorEntityDescription)
    )


class Beeps(PassiveBluetoothProcessorEntity, SensorEntity):
    @property
    def native_value(self):
        return self.processor.entity_data.get(self.entity_key)
