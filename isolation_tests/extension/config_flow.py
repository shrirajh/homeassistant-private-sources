import voluptuous as vol
from homeassistant.config_entries import ConfigFlow, OptionsFlow


class ShakerFlow(ConfigFlow, domain="shaker"):
    VERSION = 1
    MINOR_VERSION = 1

    def __init__(self):
        self.asked = 0

    async def async_step_user(self, user_input=None):
        self.asked += 1
        errors = {}
        if user_input is not None:
            if user_input["start"] < 0:
                errors["start"] = "negative"
            else:
                await self.async_set_unique_id("the-one")
                self._abort_if_unique_id_configured()
                return self.async_create_entry(title=f"Asked {self.asked} times", data=user_input)
        return self.async_show_form(
            step_id="user", data_schema=vol.Schema({vol.Required("start"): int}), errors=errors
        )

    @staticmethod
    def async_get_options_flow(config_entry):
        return Options()


class Options(OptionsFlow):
    async def async_step_init(self, user_input=None):
        if user_input is not None:
            return self.async_create_entry(data={**self.config_entry.data, **user_input})
        return self.async_show_form(
            step_id="init", data_schema=vol.Schema({vol.Optional("fast"): bool})
        )
