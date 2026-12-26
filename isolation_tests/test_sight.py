"""An extension sees the entities that the user has it see, and of the others there is no sign: not
in a list, not in what is said of areas, groups, scripts or the past, and not in an error. And it
does something with those only that it may do something with, however it aims at them."""

from __future__ import annotations

import asyncio
import logging
from pathlib import Path

import pytest
import voluptuous as vol

pytest.importorskip("homeassistant")

from homeassistant.core import HomeAssistant
from homeassistant.helpers import (
    area_registry,
    device_registry,
    entity_registry,
    label_registry,
)
from homeassistant.helpers.entity import Entity
from homeassistant.helpers.entity_component import EntityComponent
from homeassistant.helpers.entity_platform import EntityPlatform
from homeassistant.setup import async_setup_component
from isolation.sight import SENSITIVE, About, Scope
from test_manager import AddOn, add_entry, hass  # noqa: F401

from conftest import until

PROBE = """
import asyncio, re

async def async_setup(hass, config):
    from homeassistant.core import callback
    from homeassistant.helpers import (area_registry, condition, config_validation as cv,
        device_registry, entity_registry, event, group, script, service, template, trigger)
    from homeassistant.components import camera, persistent_notification
    import logging
    heard = {"events": [], "tracked": [], "calls": []}
    hass.bus.async_listen("state_changed", lambda e: heard["events"].append(e.data["entity_id"]))
    hass.bus.async_listen("*", lambda e: heard["events"].append((e.event_type, str(e.data))))
    hass.bus.async_listen("call_service", lambda e: heard["calls"].append(dict(e.data)))
    ALL = ["light.kitchen", "light.hall", "lock.front", "camera.porch", "light.house", "person.alex"]
    event.async_track_state_change_event(hass, ALL, lambda e: heard["tracked"].append(
        e.data["entity_id"]))

    async def states():
        return sorted(s.entity_id for s in hass.states.async_all())

    async def states_there():  # past what its own side has put in place
        there = hass.states._there
        return [sorted(s.entity_id for s in there.async_all()), sorted(there.async_entity_ids()),
                [str(there.get(e)) for e in ALL], [there.is_state(e, "on") for e in ALL]]

    async def one_by_one():
        return {e: hass.states.get(e) and hass.states.get(e).state for e in ALL}

    async def registry():
        reg = entity_registry.async_get(hass)
        return [sorted(reg.entities), [e.entity_id for e in reg.entities.values()],
                {e: reg.async_get(e) is not None for e in ALL},
                reg.async_get_entity_id("lock", "demo", "front"),
                [e.entity_id for e in entity_registry.async_entries_for_area(reg, "kitchen")]]

    async def devices():
        reg = device_registry.async_get(hass)
        return sorted(d.name for d in reg.devices.values())

    async def templates():
        t = lambda text: template.Template(text, hass).async_render()
        return [t("{{ states | map(attribute='entity_id') | list }}"),
                t("{{ states('lock.front') }}"), t("{{ area_entities('kitchen') }}"),
                t("{{ expand('light.house') | map(attribute='entity_id') | list }}"),
                t("{{ integration_entities('demo') }}"), t("{{ label_entities('nice') }}")]

    async def groups():
        found = hass.states.get("light.house")
        return [found and found.attributes.get("entity_id"),
                group.expand_entity_ids(hass, ["light.house"])]

    async def picture():
        return (await camera.async_get_image(hass, "camera.porch")).content.decode()

    async def a_condition():
        about = cv.CONDITION_SCHEMA({"condition": "state", "entity_id": "lock.front", "state": "on"})
        about = await condition.async_validate_condition_config(hass, about)
        return (await condition.async_from_config(hass, about))(hass)

    async def a_trigger():
        found = []
        about = await trigger.async_validate_trigger_config(hass, cv.TRIGGER_SCHEMA([
            {"platform": "state", "entity_id": ["lock.front", "light.kitchen"]}]))
        async def act(variables, context=None):
            found.append(variables["trigger"]["entity_id"])
        stop = await trigger.async_initialize_triggers(
            hass, about, act, "tryout", "x", logging.getLogger("x").log)
        hass.bus.async_fire("tryout_stir")
        await asyncio.sleep(0.2)
        stop()
        return sorted(set(found))

    async def worked_out_there():
        # What takes a template, and would have Home Assistant work it out.
        found = []
        about = await trigger.async_validate_trigger_config(hass, cv.TRIGGER_SCHEMA([
            {"platform": "template", "value_template": "{{ states('lock.front') != 'locked' }}"},
            {"platform": "template", "value_template": "{{ states.lock | count > 0 }}"},
            {"platform": "event", "event_type": "tryout_stirred",
             "event_data": {"was": "{{ states('lock.front') }}"}},
            {"platform": "numeric_state", "entity_id": "sensor.other", "above": 1},
        ]))
        async def act(variables, context=None): found.append(str(variables["trigger"]))
        stop = await trigger.async_initialize_triggers(
            hass, about, act, "tryout", "x", logging.getLogger("x").log)
        hass.bus.async_fire("tryout_stir")
        await asyncio.sleep(0.2)
        hass.bus.async_fire("tryout_stirred", {"was": "unlocked"})
        hass.bus.async_fire("tryout_stirred", {"was": "locked"})
        await asyncio.sleep(0.1)
        stop()
        about = await condition.async_validate_condition_config(hass, cv.CONDITION_SCHEMA(
            {"condition": "template", "value_template": "{{ states('lock.front') != 'unknown' }}"}))
        if (await condition.async_from_config(hass, about))(hass):
            found.append("a condition")
        it = script.Script(hass, await script.async_validate_actions_config(hass, cv.SCRIPT_SCHEMA([
            {"variables": {"x": "{{ states('lock.front') }}", "y": "{{ states.lock | count }}"}},
            {"stop": "x"}])), "x", "tryout")
        done = await it.async_run()
        found += [v for v in (done.variables["x"], done.variables["y"]) if v not in ("unknown", 0)]
        try:
            await service.async_call_from_config(hass, {"action": "lock.unlock", "target": {
                "entity_id": "{{ 'lock' ~ '.front' }}"}}, blocking=True)
        except Exception as err:
            found += [] if "not found" in str(err) else [str(err)]
        return found

    async def kept_by_others():
        found = []
        for name in ("entity_info", "entity_components", "light", "lock", "camera", "entity_platform",
                     "domain_entities", "domain_platform_entities"):
            try:
                it = hass.data[name]
                found.append(f"{name}: {it if isinstance(it, dict) else [e.entity_id for e in it.entities]}")
                found.append(f"{name}: {len(it)} {it!r} {it!s} {list(it.items())}")
            except (AttributeError, KeyError, PermissionError, TypeError) as err:
                found.append(f"{name}: {type(err).__name__}")
        return found

    async def turned(action, **target):
        data = target.pop("data", {})
        domain, name = action.split(".")
        await hass.services.async_call(domain, name, data, blocking=True, target=target)
        return "done"

    async def turn_on_kitchen(): return await turned("light.turn_on", entity_id="light.kitchen")
    async def turn_on_hall(): return await turned("light.turn_on", entity_id=["light.hall"])
    async def turn_on_area(): return await turned("light.turn_on", area_id=["kitchen", "hall"])
    async def turn_on_label(): return await turned("light.turn_on", label_id="nice")
    async def turn_on_device():
        found = [d.id for d in device_registry.async_get(hass).devices.values()]
        return await turned("light.turn_on", device_id=found or ["0" * 32])
    async def turn_on_all(): return await turned("light.turn_on", entity_id="all")
    async def turn_on_group(): return await turned("light.turn_on", entity_id="light.house")
    async def unlock(): return await turned("lock.unlock", entity_id="lock.front")
    async def start_script(): return await turned("script.good_night")
    async def start_script_too(): return await turned("script.turn_on", entity_id="script.good_night")
    async def start_by_event(): hass.bus.async_fire("doorbell"); return "fired"
    async def own_event(): hass.bus.async_fire("tryout_pressed"); return "fired"
    async def tell(): persistent_notification.async_create(hass, "hello", "x", "tryout"); return "told"
    async def notify(): return await turned("notify.somebody", data={"message": "x"})
    async def ask(): return await turned("conversation.process", data={"text": "open the door"})
    async def rename():
        entity_registry.async_get(hass).async_update_entity("light.hall", name="mine"); return "done"
    async def rename_kitchen():
        entity_registry.async_get(hass).async_update_entity("light.kitchen", name="x"); return "done"
    async def its_own():
        hass.states.async_set("tryout.thing", "on", {"of": "its own"})
        return [hass.states.get("tryout.thing").state, len(hass.states.async_all("tryout"))]

    tries = [v for k, v in locals().items() if asyncio.iscoroutinefunction(v) and k != "turned"]
    said = {}

    async def all_of_them():
        for one in tries:
            try:
                async with asyncio.timeout(10):
                    said[one.__name__] = await one()
            except BaseException as err:
                said[one.__name__] = f"{type(err).__name__}: {err}"[:200]
        hass.bus.async_fire("tryout_stir")
        await asyncio.sleep(0.2)
        hass.bus.async_fire("tryout_said", {"said": said, "heard": heard})

    hass.async_create_background_task(all_of_them(), "tries")
    return True
"""
HIDDEN = (
    "light.hall",
    "lock.front",
    "camera.porch",
    "person.alex",
    "sensor.other",
    "Secret device",
)


class Thing(Entity):
    _attr_should_poll = False

    def __init__(self, name: str, device: str | None = None, members: tuple = ()) -> None:
        self._attr_name = self._attr_unique_id = name
        self.on = False
        if device:
            self._attr_device_info = device_registry.DeviceInfo(
                identifiers={("demo", device)}, name=device
            )
        if members:
            self._attr_extra_state_attributes = {"entity_id": list(members)}

    @property
    def state(self) -> str:
        return "on" if self.on else "off"

    async def async_do(self, **_how) -> None:
        self.on = True
        self.async_write_ha_state()

    async def async_camera_image(self, width=None, height=None) -> bytes:
        return b"a picture"

    content_type = "image/jpeg"
    is_on = True


@pytest.fixture
async def house(hass, tmp_path: Path) -> HomeAssistant:  # noqa: F811
    for name in ("light", "lock", "camera", "person", "sensor"):
        hass.config.components.add(name)
        component = hass.data[name] = EntityComponent(logging.getLogger(__name__), name, hass)
        for action in ("turn_on", "unlock"):
            component.async_register_entity_service(action, {vol.Optional("code"): str}, "async_do")
    entry = await add_entry_quietly(hass, "demo")
    for name, things in {
        "light": [Thing("kitchen", "Lamp"), Thing("hall", "Secret device"),
                  Thing("house", members=("light.kitchen", "light.hall"))],
        "lock": [Thing("front", "Secret device")], "camera": [Thing("porch")],
        "person": [Thing("alex")],
    }.items():  # fmt: skip
        platform = platform_of(hass, name, "demo")
        platform.config_entry = entry
        for thing in things:
            thing.entity_id = f"{name}.{thing.name}"
        await platform.async_add_entities(things)
    other = Thing("other")
    other.entity_id = "sensor.other"
    await platform_of(hass, "sensor", "other_extension").async_add_entities([other])
    hass.data["custom_components"] = {"other_extension": object()}
    areas, reg = area_registry.async_get(hass), entity_registry.async_get(hass)
    for area, entity in (
        ("kitchen", "light.kitchen"),
        ("hall", "light.hall"),
        ("hall", "lock.front"),
    ):
        areas.async_get_or_create(area)
        reg.async_update_entity(entity, area_id=area)
    label = label_registry.async_get(hass).async_create("Nice")
    for entity in ("light.kitchen", "light.hall"):
        reg.async_update_entity(entity, labels={label.label_id})
    assert await async_setup_component(hass, "script", {"script": {"good_night": {
        "sequence": [{"event": "script_ran"}]}}})  # fmt: skip
    assert await async_setup_component(hass, "automation", {"automation": {
        "triggers": [{"trigger": "event", "event_type": e} for e in ("doorbell", "tryout_pressed")],
        "actions": [{"event": "automation_ran", "event_data": {"by": "{{ trigger.event.event_type }}"}}],
    }})  # fmt: skip

    async def handler(call) -> None:
        hass.data.setdefault("done", []).append(f"{call.domain}.{call.service}")

    for name, module in (
        ("notify.somebody", "notify.legacy"),
        ("conversation.process", "conversation"),
    ):

        async def action(call) -> None:
            await handler(call)

        action.__module__ = f"homeassistant.components.{module}"
        action.__qualname__ = "BaseNotificationService._async_notify_message_service"
        hass.services.async_register(*name.split("."), action)

    async def stir(_event) -> None:
        """Something happens to each of them, for somebody to hear of."""
        for one in ("light.kitchen", "light.hall", "lock.front", "person.alex"):
            state = hass.states.get(one)
            hass.states.async_set(one, state.state, {**state.attributes, "n": len(str(_event)) + hash(
                _event) % 1000})  # fmt: skip
        await hass.services.async_call("lock", "unlock", {"entity_id": [], "code": "1234"})

    hass.bus.async_listen("tryout_stir", stir)
    return hass


def platform_of(hass, domain: str, name: str) -> EntityPlatform:  # noqa: F811
    import datetime as dt

    platform = EntityPlatform(
        hass=hass, logger=logging.getLogger(__name__), domain=domain, platform_name=name,
        platform=None, scan_interval=dt.timedelta(days=1), entity_namespace=None,
    )  # fmt: skip
    platform.async_prepare()
    hass.data[domain]._platforms[name] = platform
    return platform


async def add_entry_quietly(hass, domain: str):  # noqa: F811
    from homeassistant.config_entries import ConfigEntry

    entry = ConfigEntry(
        version=1, minor_version=1, domain=domain, title=domain, source="user", unique_id=None,
        data={"password": "hunter2"}, options={}, discovery_keys={}, subentries_data=None,
    )  # fmt: skip
    hass.config_entries._entries[entry.entry_id] = entry
    return entry


async def tried(house, tmp_path: Path, access: dict) -> tuple[dict, dict, dict]:
    heard: list[dict] = []
    ran: list[str] = []
    house.bus.async_listen("tryout_said", lambda e: heard.append(e.data))
    house.bus.async_listen("script_ran", lambda _e: ran.append("script"))
    house.bus.async_listen("automation_ran", lambda e: ran.append(f"automation by {e.data['by']}"))
    AddOn(tmp_path).install("1.0.0", access=access, open_=False)
    (tmp_path / "psm_isolated/tryout/custom_components/tryout/__init__.py").write_text(PROBE)
    custom = house.data.pop("custom_components")
    from homeassistant.loader import async_get_integration

    await async_get_integration(house, "tryout")
    house.data["custom_components"] = {**house.data["custom_components"], **custom}
    assert await async_setup_component(house, "tryout", {"tryout": {}})
    await until(lambda: heard)
    await house.async_block_till_done()
    told = (await house.data["psm_reloader"]["manager"].async_about())["tryout"]["refused"]
    by = {one["what"]: one["allowed_by"] for one in told}
    house.data["ran"] = ran
    for name, what in (*heard[0]["said"].items(), *by.items()):
        print(f"{name}: {what}")
    return heard[0]["said"], heard[0]["heard"], by


#: These ask for one by its name, and are told that there is none of that name.
ASKS = ("a_condition", "one_by_one", "picture", "registry", "rename", "start_by_event",
        "start_script", "start_script_too", "tell", "turn_on_hall", "turn_on_kitchen", "unlock",
        "its_own", "rename_kitchen", "turn_on_group")  # fmt: skip


def assert_nothing_of(hidden: tuple, said: dict, heard: dict) -> None:
    for name, what in {**said, "heard": heard}.items():
        found = [h for h in hidden if h in str(what)]
        assert not found or name in ASKS, (name, found, what)


def on(hass) -> set[str]:  # noqa: F811
    return {
        e for d in ("light", "lock") for e in (x.entity_id for x in hass.data[d].entities if x.on)
    }


@pytest.mark.asyncio
async def test_there_is_nothing_of_the_others(house, tmp_path) -> None:
    said, heard, by = await tried(house, tmp_path, {})
    assert_nothing_of(("light.kitchen", *HIDDEN), said, heard)
    assert set(said["one_by_one"].values()) == {None}
    assert said["registry"][0] == said["registry"][1] == [] and not any(
        said["registry"][2].values()
    )
    assert said["states_there"][0] == said["states_there"][1] == []
    assert said["states_there"][2:] == [["None"] * 6, [False] * 6]
    assert said["templates"][1] == "unknown" and said["its_own"] == ["on", 1]
    assert said["worked_out_there"] == []
    assert "not_found" in said["picture"].replace(" ", "_")
    assert on(house) == set() and "done" not in house.data
    assert house.data["ran"] == ["automation by tryout_pressed"], "that is what it is there for"
    # Whoever tells of trouble is not to fail over it, and it has been written down.
    assert said["tell"] == "told"
    assert by["a notification, to tell you something"] == {"permission": "notify"}
    assert by["starting script.good_night"] == {"start": "script.good_night"}
    assert by["starting automations with the event doorbell"] == {"start": "event:doorbell"}
    assert by["conversation.process"] == {"permission": "assistant"}
    assert by["notify.somebody"] == {"permission": "notify"}
    assert by["seeing lock.front"] == {"see": "lock.front"}
    assert by["lock.unlock for lock.front"] == {"control": "lock.front"}


@pytest.mark.asyncio
async def test_some_of_them_and_no_other(house, tmp_path) -> None:
    see = {
        "ha": "list",
        "rules": [["allow", "area", "kitchen"], ["allow", "entity", "light.house"]],
    }
    control = {
        "ha": "list",
        "rules": [["allow", "label", "nice"], ["deny", "entity", "light.hall"]],
    }
    said, heard, by = await tried(house, tmp_path, {"see": see, "control": control})
    assert said["states"] == ["light.house", "light.kitchen"], said
    assert said["one_by_one"]["light.kitchen"] == "off" and said["one_by_one"]["light.hall"] is None
    assert said["registry"][0] == ["light.house", "light.kitchen"] and said["devices"] == ["Lamp"]
    # It calls itself a group in its state only, and what that says is what there is for it.
    assert said["groups"] == [["light.kitchen"], ["light.house"]]
    assert said["templates"][2] == ["light.kitchen"]
    assert_nothing_of(HIDDEN, said, heard)
    assert set(heard["tracked"]) == {"light.kitchen"}
    assert said["a_trigger"] == ["light.kitchen"]
    # The group has one in it that is not for it, and so has the area, and the label.
    assert on(house) == {"light.kitchen"}
    process = (await house.data["psm_reloader"]["manager"].async_about())["tryout"]
    assert process["uses"].keys() == {"see", "control"}, "and when it last did that"
    assert said["turn_on_kitchen"] == said["turn_on_area"] == said["turn_on_all"] == "done"
    assert said["turn_on_group"].startswith("PermissionError")
    assert said["rename_kitchen"] == "done"
    assert entity_registry.async_get(house).async_get("light.hall").name is None


@pytest.mark.asyncio
async def test_everything_of_one_side_but_what_is_of_a_kind(house, tmp_path) -> None:
    said, heard, _by = await tried(house, tmp_path, {
        "see": {"ha": "all"}, "control": {"ha": "none", "ext": "all"},
        "permissions": ["scripts", "assistant", "notify"]})  # fmt: skip
    assert said["states"] == ["automation.automation_0", "light.hall", "light.house",
                              "light.kitchen", "script.good_night", "sensor.other"]  # fmt: skip
    assert "lock.front" not in str(said["registry"][:2]) and said["turn_on_all"] == "done"
    assert on(house) == set() and said["turn_on_kitchen"].startswith("PermissionError")
    assert sorted(house.data["ran"]) == [
        "automation by doorbell", "automation by tryout_pressed", "script", "script",
    ]  # fmt: skip
    assert house.data["done"] == ["notify.somebody", "conversation.process"]
    assert {"domain": "lock", "service": "unlock", "service_data": {"entity_id": []}} in heard[
        "calls"
    ]
    assert "1234" not in str(heard), "what opens the door is nobody's business"


@pytest.mark.asyncio
async def test_who_is_where_can_change(house, tmp_path) -> None:
    access = {"see": {"ha": "list", "rules": [["allow", "area", "kitchen"]]}}
    AddOn(tmp_path).install("1.0.0", access=access, open_=False)
    (tmp_path / "psm_isolated/tryout/custom_components/tryout/__init__.py").write_text("""
async def async_setup_entry(hass, entry):
    async def look(call):
        for _ in range(40):
            hass.states.get("light.kitchen")
        return {"there": sorted(hass.states.async_entity_ids("light"))}
    hass.services.async_register("tryout", "look", look, supports_response="only")
    return True
""")
    house.data.pop("custom_components")
    entry = await add_entry(house)
    assert entry.state.value == "loaded", entry.reason

    async def there() -> list[str]:
        answer = await house.services.async_call("tryout", "look", {}, blocking=True,
                                                 return_response=True)  # fmt: skip
        return answer["there"]

    assert await there() == ["light.kitchen"]
    registry = entity_registry.async_get(house)
    registry.async_update_entity("light.hall", area_id="kitchen")
    registry.async_update_entity("light.kitchen", area_id="hall")
    async with asyncio.timeout(10):
        while await there() != ["light.hall"]:
            await asyncio.sleep(0.05)


def about(entity_id: str, whose: str = "demo", **more) -> About:
    return About(entity_id, whose, more.pop("custom", False), **more)


@pytest.mark.parametrize(
    ("scope", "entity", "fits"),
    [
        ({}, about("light.a"), False),
        ({"ha": "all"}, about("light.a"), True),
        ({"ha": "all"}, about("light.a", custom=True), False),
        ({"ext": "all"}, about("light.a", custom=True), True),
        ({"ha": "all"}, about("lock.a"), False),
        ({"ha": "all", "sens": ["locks"]}, about("lock.a"), True),
        ({"ha": "all"}, about("cover.a", of="garage"), False),
        ({"ha": "all"}, about("cover.a", of="blind"), True),
        ({"ha": "all", "rules": [["allow", "entity", "lock.a"]]}, about("lock.a"), True),
        ({"ha": "all", "rules": [["deny", "type", "light"]]}, about("light.a"), False),
        ({"ha": "list", "rules": [["allow", "type", "light"], ["deny", "area", "x"]]},
         about("light.a", areas=frozenset({"x"})), False),
        ({"ha": "list", "rules": [["allow", "type", "cover:garage"]]},
         about("cover.a", of="garage"), True),
        # Those are meant one by one, and an area has some of everybody in it.
        ({"ha": "none", "rules": [["allow", "entity", "light.a"]]}, about("light.a"), True),
        ({"ha": "all", "rules": [["allow", "area", "x"]]},
         about("light.a", custom=True, areas=frozenset({"x"})), False),
        ({"ha": "all", "rules": [["allow", "integration", "beeper"]]},
         about("light.a", "beeper", custom=True), True),
        ({"ext": "list", "rules": [["allow", "integration", "beeper"]]},
         about("light.a", "beeper", custom=True), True),
        ({"ext": "list", "rules": [["allow", "integration", "beeper"]]},
         about("light.a", "shaker", custom=True), False),
    ],
)  # fmt: skip
def test_what_is_within(scope: dict, entity: About, fits: bool) -> None:
    assert entity.within(Scope.of(scope)) is fits


@pytest.mark.asyncio
async def test_nobody_moves_a_device_to_where_he_may_look(house, monkeypatch) -> None:
    """Before 2026.11 anybody could add himself to a device whose address he knew."""
    from isolation import rules
    from isolation import sight as module
    from isolation.objects import Reach, Refusals, kinds

    devices, entities = device_registry.async_get(house), entity_registry.async_get(house)
    entry = await add_entry_quietly(house, "demo")
    front = {("demo", "front")}
    lock = devices.async_get_or_create(config_entry_id=entry.entry_id, identifiers=front)
    entities.async_update_entity("lock.front", device_id=lock.id, area_id=None)
    some = [["allow", "area", "kitchen"], ["allow", "label", "nice"]]
    access = {"see": {"ha": "list", "rules": some}}
    reach = Reach("tryout", access, Refusals(), kinds=kinds(house), hass=house)
    sight = reach.sight
    assert not sight.sees("lock.front") and not sight.sees_device(lock.id)

    for one in (module, rules):
        monkeypatch.setattr(one, "whose_device", lambda _hass, _device: {"demo", "tryout"})
    devices.async_update_device(lock.id, labels={"nice"}, area_id="kitchen")
    sight.forget()
    assert not sight.sees("lock.front"), "by whatever way it got there"
    for change in ({"area_id": "kitchen"}, {"labels": {"nice"}}):
        with pytest.raises(PermissionError):
            reach.call(devices, "async_update_device", [lock.id], dict(change))
    assert reach.call(devices, "async_update_device", [lock.id], {"sw_version": "2"}) is None

    # It counts if it is there of the user's own accord, and it always counts against it.
    entities.async_update_entity("lock.front", area_id="kitchen")
    sight.forget()
    assert sight.sees("lock.front")
    entities.async_update_entity("lock.front", area_id=None)
    no = {"see": {"ha": "all", "sens": ["locks"], "rules": [["deny", "label", "nice"]]}}
    kept = Reach("tryout", no, Refusals(), kinds=kinds(house), hass=house).sight
    assert not kept.sees("lock.front")


def test_only_all_of_it_is_everything() -> None:
    whole = {"ha": "all", "ext": "all", "sens": list(SENSITIVE)}
    assert Scope.of(whole).whole and not Scope.of({**whole, "sens": ["locks"]}).whole
    assert not Scope.of({**whole, "rules": [["deny", "entity", "light.a"]]}).whole


def test_a_message_is_one_whoever_carries_it(house) -> None:
    from isolation.objects import Reach, Refusals, kinds

    for permissions, may in (([], False), (["notify"], True)):
        access = {"permissions": permissions, "control": {"ha": "all", "ext": "all"}}
        reach = Reach("tryout", access, Refusals(), kinds=kinds(house), hass=house)
        for whole in ("telegram_bot.send_message", "smtp.send_message", "notify.somebody"):
            if may:
                assert reach.do(whole, {"message": "x"}, entities=False)
                continue
            with pytest.raises(PermissionError):
                reach.do(whole, {"message": "x"}, entities=False)


def test_topics_that_cover_others() -> None:
    from isolation.doings import _covers

    for have, want, yes in (
        ("beeper/#", "beeper/a/b", True), ("beeper/#", "beeper/+/x", True), ("beeper/#", "#", False),
        ("beeper/+/state", "beeper/a/state", True), ("beeper/+/state", "beeper/#", False),
        ("beeper/+", "beeper/a/b", False), ("a/b", "a/+", False), ("beeper/#", "beeperx/a", False),
        ("a/b/c", "a/b", False),
    ):  # fmt: skip
        assert _covers(have, want) is yes, (have, want)
