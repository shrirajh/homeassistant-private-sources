"""What one integration offers and another one uses, by way of Home Assistant. It is the same
wherever each of them runs."""

from __future__ import annotations

import asyncio
import itertools

import pytest

pytest.importorskip("homeassistant")

from homeassistant.config_entries import ConfigEntryState
from homeassistant.helpers import llm
from homeassistant.loader import async_get_integration
from homeassistant.setup import async_setup_component
from test_manager import AddOn, add_entry, hass, helper  # noqa: F401

pytestmark = pytest.mark.asyncio

KITCHEN = """
import voluptuous as vol
from homeassistant.helpers import config_validation as cv, llm, selector

def answer(data):
    return llm.ToolResult(data=data) if hasattr(llm, "ToolResult") else data

class Kettle(llm.Tool):
    name, description, integration = "boil", "Boils water", "kitchen"
    annotations = llm.ToolAnnotations(read_only=False, open_world=False)
    parameters = vol.Schema({{
        vol.Required("cups", description="How many"): vol.All(vol.Coerce(int), vol.Range(1, 9)),
        vol.Optional("whose"): selector.TextSelector(),
        vol.Optional("tea", default="black"): vol.In(["black", "green"]),
    }})

    def __init__(self, boiled):
        self.boiled = boiled

    async def async_call(self, hass, tool_input, llm_context):
        self.boiled.append(tool_input.tool_args)
        return answer({{**tool_input.tool_args, "times": len(self.boiled),
                       "by": llm_context.assistant}})

class Clock(llm.Tool):
    name, integration = "time", "kitchen"

    async def async_call(self, hass, tool_input, llm_context):
        return answer({{"time": "late"}})

class Oven(llm.Tool):
    def __init__(self, hottest):
        self.name, self.integration = "bake", "kitchen"
        self.description = f"Up to {{hottest}} degrees"
        self.parameters = vol.Schema({{vol.Optional("degrees"): cv.positive_int}})

    async def async_call(self, hass, tool_input, llm_context):
        raise llm.HomeAssistantError("it is out of order")

class Kitchen(llm.API):
    def __init__(self, hass):
        super().__init__(hass=hass, id="kitchen", name="Kitchen")
        self.boiled = []

    async def async_get_api_instance(self, llm_context):
        return llm.APIInstance(self, "You can cook", llm_context, [Kettle(self.boiled), Clock(),
                               Oven(250)], custom_serializer=llm.selector_serializer)

async def async_setup(hass, config):
    return True

async def async_setup_entry(hass, entry):
    entry.async_on_unload(llm.async_register_api(hass, Kitchen(hass)))
    return True

async def async_unload_entry(hass, entry):
    return True
"""

COOK = """
import dataclasses
from homeassistant.core import SupportsResponse
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import llm
try:
    from probatio import to_openapi
except ImportError:
    from voluptuous_openapi import convert as to_openapi

async def async_setup(hass, config):
    async def cook(call):
        asks = llm.LLMContext(platform="tryout", context=call.context, language="en",
                              assistant="cook", device_id=None)
        api = await llm.async_get_api(hass, "kitchen", asks)
        found = {{t.name: [t.description, t.integration, dataclasses.asdict(t.annotations),
                 to_openapi(t.parameters, custom_serializer=api.custom_serializer)]
                 for t in api.tools}}
        async def use(name, **args):
            try:
                got = await api.async_call_tool(llm.ToolInput(tool_name=name, tool_args=args))
                return [getattr(got, "data", got), getattr(got, "error", False)]
            except HomeAssistantError as err:
                return f"{{type(err).__name__}}: {{err}}"
        return {{"tools": found, "prompt": api.api_prompt, "used": [
            await use("boil", cups="2"), await use("boil", cups=3, whose="hers", tea="green"),
            await use("time"), await use("bake", degrees=200), await use("fry")]}}

    hass.services.async_register("tryout", "cook", cook, supports_response=SupportsResponse.ONLY)
    return True

async def async_setup_entry(hass, entry):
    return True

async def async_unload_entry(hass, entry):
    return True
"""


async def test_offering_tools_takes_the_permission(hass, tmp_path) -> None:  # noqa: F811
    """The same as using them. Without it there are none, and the integration goes on."""
    kitchen = AddOn(tmp_path, "kitchen")
    kitchen.code = KITCHEN
    kitchen.install("1.0.0", access={"permissions": ["notify"]}, open_=False)
    assert await async_setup_component(hass, "psm_reloader", {})
    entry = await add_entry(hass, "kitchen")
    assert entry.state is ConfigEntryState.LOADED
    assert "kitchen" not in hass.data.get("llm", {})
    extension = hass.data["psm_reloader"]["manager"].extensions["kitchen"]
    [refused] = extension.refusals.all()
    assert refused["what"] == "offering tools to assistants"
    assert refused["allowed_by"] == {"permission": "assistant"}
    assert await hass.config_entries.async_unload(entry.entry_id), "with what undoes nothing"


@pytest.mark.parametrize("may", [True, False])
async def test_tools_by_a_part_of_its_own(hass, tmp_path, may: bool) -> None:  # noqa: F811
    """Home Assistant asks for them on its loop, each time that somebody says something."""
    platforms = pytest.importorskip("homeassistant.components.llm")
    kitchen = AddOn(tmp_path, "kitchen")
    kitchen.code, kitchen.more = (
        KITCHEN,
        {
            "llm.py": """
from homeassistant.components.llm import LLMTools
from homeassistant.core import callback
from . import Kettle

@callback
def async_get_tools(hass, llm_context, api_id):
    return LLMTools(tools=[Kettle([])], prompt="Tea is ready") if api_id == "assist" else None
"""
        },
    )
    given = {"permissions": ["assistant"]} if may else {"permissions": ["notify"]}
    kitchen.install("1.0.0", access=given, open_=False)
    assert await async_setup_component(hass, "psm_reloader", {})
    hass.data[platforms.DATA_PLATFORMS] = platforms.LazyIntegrationPlatforms(
        hass, "llm", platforms._process_llm_tools_platform
    )
    await add_entry(hass, "kitchen")
    asks = llm.LLMContext(
        platform="test", context=None, language="en", assistant="cook", device_id=None
    )
    async with asyncio.timeout(20):
        found = await platforms.async_get_tools(hass, asks, "assist")
    assert ([t.name for t in found.tools], found.prompt) == (
        (["boil"], "Tea is ready") if may else ([], None)
    )


async def test_tools_for_an_assistant(hass, tmp_path) -> None:  # noqa: F811
    """One brings them along, and the other one is the assistant."""
    kitchen, cook = AddOn(tmp_path, "kitchen"), AddOn(tmp_path)
    kitchen.code, cook.code = KITCHEN, COOK
    found = {}
    for at, where in enumerate([(False, False), (False, True), (True, True), (True, False)]):
        kitchen.install(f"1.0.{at}", isolated=where[0])
        cook.install(f"1.0.{at}", isolated=where[1])
        assert await async_setup_component(hass, "psm_reloader", {})
        for domain in ("kitchen", "tryout"):
            if at == 0:
                await add_entry(hass, domain)
            else:
                await helper().async_reload_integration(hass, domain)
        found[where] = await hass.services.async_call(
            "tryout", "cook", {}, blocking=True, return_response=True
        )
    inside = found[False, False]
    assert list(inside["tools"]) == ["boil", "time", "bake"], "all of them"
    assert inside["used"][1][0] == {
        "cups": 3,
        "whose": "hers",
        "tea": "green",
        "times": 2,
        "by": "cook",
    }
    assert "out of order" in inside["used"][3]
    for where, one in itertools.islice(found.items(), 1, None):
        assert one == inside, f"apart: {where}"


async def test_a_plain_function_that_hangs_does_not_hold_up_home_assistant(
    hass, tmp_path  # noqa: F811
) -> None:  # fmt: skip
    """Home Assistant calls some on its loop, as it does to know whether a state has changed much."""
    kitchen = AddOn(tmp_path, "kitchen")
    kitchen.code = KITCHEN
    kitchen.more = {
        "significant_change.py": """
import time
from homeassistant.core import callback

@callback
def async_check_significant_change(hass, old, old_attrs, new, new_attrs, **kwargs):
    if new == "stuck":
        time.sleep(600)
    return new != old
"""
    }
    kitchen.install("1.0.0")
    assert await async_setup_component(hass, "psm_reloader", {})
    await add_entry(hass, "kitchen")
    integration = await async_get_integration(hass, "kitchen")
    part = await integration.async_get_platform("significant_change")
    changed = part.async_check_significant_change
    assert changed(hass, "1", {}, "2", {}) is True and changed(hass, "1", {}, "1", {}) is False
    extension = hass.data["psm_reloader"]["manager"].extensions["kitchen"]
    extension.link._deadline = 0.5
    with pytest.raises(Exception, match=r"No answer within 0\.5 s"):
        changed(hass, "1", {}, "stuck", {})
    async with asyncio.timeout(60):
        while extension.runtime is None:
            await asyncio.sleep(0.05)
    assert changed(hass, "1", {}, "2", {}) is True, "and there it is again"
