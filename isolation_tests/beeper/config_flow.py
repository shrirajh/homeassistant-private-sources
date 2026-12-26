import voluptuous as vol
from homeassistant.components.bluetooth import async_discovered_service_info
from homeassistant.config_entries import ConfigFlow


class BeeperFlow(ConfigFlow, domain="beeper"):
    async def async_step_bluetooth(self, discovery_info):
        await self.async_set_unique_id(discovery_info.address)
        self._abort_if_unique_id_configured()
        self.found = discovery_info
        self.context["title_placeholders"] = {"name": discovery_info.name}
        return await self.async_step_confirm()

    async def async_step_confirm(self, user_input=None):
        if user_input is not None:
            return self.async_create_entry(title=self.found.name, data={})
        return self.async_show_form(
            step_id="confirm", description_placeholders={"name": self.found.name}
        )

    async def async_step_user(self, user_input=None):
        there = {i.address: i.name for i in async_discovered_service_info(self.hass)}
        if user_input is not None:
            await self.async_set_unique_id(user_input["address"], raise_on_progress=False)
            return self.async_create_entry(title=there[user_input["address"]], data={})
        return self.async_show_form(
            step_id="user", data_schema=vol.Schema({vol.Required("address"): vol.In(there)})
        )
