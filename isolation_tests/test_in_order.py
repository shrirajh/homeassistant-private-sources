"""Home Assistant changes a state first and tells of it then. So whoever is told of a change and
looks finds it made, whatever it was that told, and however long an extension has been running."""

from __future__ import annotations

import pytest

pytest.importorskip("homeassistant")

from homeassistant.core import StateMachine, callback
from test_manager import AddOn, add_entry, hass  # noqa: F401

from conftest import until

CODE = """
async def async_setup_entry(hass, entry):
    from homeassistant.core import callback
    from homeassistant.helpers import event
    heard = []

    def now():
        found = hass.states.get("light.lamp")
        return found and found.state

    def told(how):
        @callback
        def by(e):
            if e.data.get("entity_id") == "light.lamp":
                new = e.data.get("new_state")
                heard.append((how, new and new.state, now()))
        return by

    async def look(call):
        heard.append(("action", call.data["now"], now()))

    async def say(call):
        hass.bus.async_fire("tryout_heard", {"heard": list(heard)})
        heard.clear()

    event.async_track_state_change_event(hass, ["light.lamp"], told("helper"))
    hass.bus.async_listen("state_changed", told("bus"))
    hass.bus.async_listen("*", told("all"))
    hass.services.async_register("tryout", "look", look)
    hass.services.async_register("tryout", "say", say)

    @callback
    def reported(e):
        if e.data["entity_id"] == "light.lamp":
            heard.append(("reported", str(e.data["last_reported"]),
                          str(hass.states.get("light.lamp").last_reported)))
    hass.bus.async_listen(
        "state_reported", reported, event_filter=callback(lambda data: True))

    for _ in range(READS):
        now()
    return True

async def async_unload_entry(hass, entry):
    return True
"""


def changed(tmp_path, code: str) -> None:
    (tmp_path / "psm_isolated/tryout/custom_components/tryout/__init__.py").write_text(code)


@pytest.mark.parametrize("how", ["asks each time", "has a copy", "cannot have one"])
async def test_what_it_is_told_of_has_happened(hass, tmp_path, how) -> None:  # noqa: F811
    told = []
    hass.bus.async_listen("tryout_heard", lambda e: told.append(e.data["heard"]))
    hass.states.async_set("light.lamp", "off")
    AddOn(tmp_path).install("1.0.0")
    changed(tmp_path, CODE.replace("READS", "0" if how == "asks each time" else "40"))
    if how == "cannot have one":
        path = tmp_path / "custom_components/psm_reloader/isolation/host.py"
        gone = "\n\ndef _first(bus, kind):\n    raise AttributeError('_listeners')\n"
        path.write_text(path.read_text() + gone)

    @callback
    def automation(event) -> None:
        """As one of the user's that has it do something, and that was there before it."""
        if event.data["entity_id"] == "light.lamp":
            new = event.data["new_state"]
            hass.async_create_task(
                hass.services.async_call("tryout", "look", {"now": new and new.state})
            )

    hass.bus.async_listen("state_changed", automation)
    await add_entry(hass)
    for state in ("on", "on", "off", "unavailable", "on", None, "off"):
        if state is None:
            hass.states.async_remove("light.lamp")
        else:
            hass.states.async_set("light.lamp", state)
        told.clear()
        await hass.services.async_call("tryout", "say", blocking=True)
        await until(lambda: told)
        assert {how for how, _new, _known in told[0]}, f"it is told of each: {state}"
        behind = [one for one in told[0] if one[1] != one[2]]
        assert not behind, f"{state}: {behind}"
    link = hass.data["psm_reloader"]["manager"].extensions["tryout"].link
    asked = link.asked.get((StateMachine, "get"), 0)
    assert asked == 30 if how == "has a copy" else asked > 20, "and how it finds out is as said"


FILTERS = """
import asyncio

async def async_setup_entry(hass, entry):
    from homeassistant.core import callback
    said, heard = [], []

    @callback
    def wanted(data):
        said.append(data["entity_id"])
        return data["entity_id"] == "light.lamp"

    async def waits(event):
        heard.append(("waits", event.data["entity_id"]))

    def plain(event):
        heard.append(("plain", event.data["entity_id"]))

    @callback
    def at_once(event):
        heard.append(("at once", event.data["entity_id"]))

    undo = [hass.bus.async_listen("state_changed", how, event_filter=wanted)
            for how in (waits, plain, at_once)]
    hass.bus.async_listen("*", at_once, callback(lambda data: "nobody" in data))

    async def say(call):
        while len(heard) < call.data["count"]:  # one of them in a thread
            await asyncio.sleep(0.01)
        hass.bus.async_fire("tryout_heard", {"heard": sorted(heard), "said": sorted(said)})
        heard.clear(), said.clear()
        for one in undo:
            one()
    hass.services.async_register("tryout", "say", say)
    return True

async def async_unload_entry(hass, entry):
    return True
"""


async def test_it_says_itself_what_it_wants_to_hear_of(hass, tmp_path) -> None:  # noqa: F811
    told = []
    hass.bus.async_listen("tryout_heard", lambda e: told.append(dict(e.data)))
    may = {"see": {"rules": [["allow", "entity", f"light.{n}"] for n in ("lamp", "other")]}}
    AddOn(tmp_path).install("1.0.0", access=may, open_=False)
    changed(tmp_path, FILTERS)
    await add_entry(hass)
    for again in (False, True):
        for name in ("lamp", "other", "secret"):
            hass.states.async_set(f"light.{name}", str(again))
        count = {"count": 0 if again else 3}
        await hass.services.async_call("tryout", "say", count, blocking=True)
        await until(lambda n=again + 1: len(told) == n)
    lamp, other = "light.lamp", "light.other"
    assert told[0] == {
        "heard": [("at once", lamp), ("plain", lamp), ("waits", lamp)],
        "said": [lamp] * 3 + [other] * 3,
    }, "and not of what it does not see"
    assert told[1] == {"heard": [], "said": []}, "it does not listen any more"


READS_WHILE_THINGS_CHANGE = """
async def async_setup_entry(hass, entry):
    import time
    from homeassistant.core import callback
    from homeassistant.helpers import event

    event.async_track_state_change_event(hass, ["sensor.meter"], callback(lambda e: None))
    hass.bus.async_fire("tryout_begins")
    time.sleep(0.3)  # until it has been told of the change, and has not got to it
    found = [hass.states.get("sensor.meter") for _ in range(40)][-1]
    hass.bus.async_fire("tryout_heard", {"heard": found.attributes["state_class"].name})
    return True
"""


async def test_it_reads_all_states_while_they_change(hass, tmp_path) -> None:  # noqa: F811
    """As at the start of Home Assistant, when everything else gets its states as well."""
    from homeassistant.components.sensor import SensorStateClass

    told = []

    @callback
    def begins(_event) -> None:
        more = {"state_class": SensorStateClass.TOTAL}
        hass.loop.call_soon(hass.states.async_set, "sensor.meter", "2", more)

    hass.bus.async_listen("tryout_heard", lambda e: told.append(e.data["heard"]))
    hass.bus.async_listen("tryout_begins", begins)
    hass.states.async_set("sensor.meter", "1")
    AddOn(tmp_path).install("1.0.0")
    changed(tmp_path, READS_WHILE_THINGS_CHANGE)
    entry = await add_entry(hass)
    assert entry.state.value == "loaded"
    await until(lambda: told)
    assert told == ["TOTAL"]
