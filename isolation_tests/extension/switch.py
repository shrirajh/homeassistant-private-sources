from homeassistant.components.switch import SwitchEntity


class Pump(SwitchEntity):
    """Written the old way, for a thread."""

    _attr_name = "Pump"
    _attr_unique_id = "pump"
    _attr_should_poll = False
    _attr_is_on = False

    def turn_on(self, **kwargs):
        self._attr_is_on = True
        self.schedule_update_ha_state()

    async def async_turn_off(self, **kwargs):
        self._attr_is_on = False
        self.async_write_ha_state()


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([Pump()])
