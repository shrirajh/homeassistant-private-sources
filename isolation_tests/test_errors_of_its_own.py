"""Most extensions have errors of their own, made of Home Assistant's or Python's. Home Assistant
goes by what they are made of, and does not know them by name."""

from __future__ import annotations

import pytest

pytest.importorskip("homeassistant")

from homeassistant.config_entries import ConfigEntryState
from homeassistant.exceptions import HomeAssistantError
from test_manager import AddOn, add_entry, hass  # noqa: F401

CODE = """
from homeassistant.exceptions import ConfigEntryNotReady, HomeAssistantError

class NotYet(ConfigEntryNotReady):
    pass

class ForPeople(HomeAssistantError):
    def __init__(self, *args, code=7, **more):
        super().__init__(*args, **more)
        self.code, self.by = code, object()

class Later(ForPeople):
    pass

class Numbered(TimeoutError):
    def __init__(self, number, thing):
        super().__init__(number, thing)
        self.number = number

    def __str__(self):
        return f"number {self.number} took too long"

class Odd(Exception):
    pass

async def async_setup(hass, config):
    async def fail(call):
        raise {
            "people": lambda: Later("Close the door first"),
            "translated": lambda: Later(translation_domain="tryout", translation_key="door",
                                        translation_placeholders={"which": "front"}),
            "numbered": lambda: Numbered(3, object()),
            "odd": lambda: Odd("something else"),
        }[call.data["how"]]()
    hass.services.async_register("tryout", "fail", fail)
    return True

async def async_setup_entry(hass, entry):
    raise NotYet("The box is still starting")
"""


async def test_home_assistant_goes_by_what_they_are_made_of(hass, tmp_path) -> None:  # noqa: F811
    AddOn(tmp_path).install("1.0.0")
    (tmp_path / "psm_isolated/tryout/custom_components/tryout/__init__.py").write_text(CODE)
    entry = await add_entry(hass)
    assert entry.state is ConfigEntryState.SETUP_RETRY, "and not one that failed for good"
    assert entry.reason == "The box is still starting"

    async def fails(how: str) -> Exception:
        with pytest.raises(Exception) as told:  # noqa: PT011
            await hass.services.async_call("tryout", "fail", {"how": how}, blocking=True)
        return told.value

    people = await fails("people")
    assert type(people) is HomeAssistantError and str(people) == "Close the door first"
    assert people.code == 7 and not hasattr(people, "by")
    assert "Later" in "".join(people.__notes__), "whoever looks further finds its name"
    translated = await fails("translated")
    assert (translated.translation_domain, translated.translation_key) == ("tryout", "door")
    assert translated.translation_placeholders == {"which": "front"}
    numbered = await fails("numbered")
    assert type(numbered) is TimeoutError and str(numbered) == "number 3 took too long"
    assert str(await fails("odd")) == "Odd: something else"
