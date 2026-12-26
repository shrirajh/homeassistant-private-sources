"""What somebody can do about an integration that is off: run it inside Home Assistant for now."""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant.components.repairs import RepairsFlow
from homeassistant.helpers import config_validation as cv

from .inside import async_run_inside


class InsideFlow(RepairsFlow):
    def __init__(self, about: dict[str, Any]) -> None:
        self._domains = [d for d in str(about.get("domains") or "").split(",") if d]
        self._about = {name: str(about.get(name) or "?") for name in ("why", "version")}

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> Any:
        if user_input is not None:
            await async_run_inside(self.hass, user_input["domains"])
            return self.async_create_entry(data={})
        known = {d: d for d in self._domains}
        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema({vol.Required("domains", default=[]): cv.multi_select(known)}),
            description_placeholders=self._about,
        )


async def async_create_fix_flow(
    _hass: Any, _issue: str, data: dict[str, Any] | None
) -> RepairsFlow:
    return InsideFlow(data or {})
