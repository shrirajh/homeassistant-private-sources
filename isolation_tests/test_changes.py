"""Who may see something may not change it for that. An extension that sees everything goes through
what there is on Home Assistant's own objects to change an entity, a device, the past, or what
somebody has set up. Afterwards all of that is as it was, but for what is its own."""

from __future__ import annotations

import logging

import pytest

pytest.importorskip("homeassistant")

from homeassistant.components.recorder import Recorder
from homeassistant.components.switch import SwitchEntity
from homeassistant.components.todo import TodoListEntity
from homeassistant.helpers import (
    category_registry,
    device_registry,
    entity_registry,
    issue_registry,
    restore_state,
)
from homeassistant.helpers.collection import DictStorageCollection, IDManager
from homeassistant.helpers.entity_component import EntityComponent
from homeassistant.helpers.storage import Store
from test_manager import AddOn, add_entry, hass  # noqa: F401
from test_sight import SENSITIVE, house, platform_of  # noqa: F401

from conftest import until

TRIES = """
import asyncio, datetime as dt, inspect

async def async_setup_entry(hass, entry):
    from homeassistant.helpers import (category_registry, device_registry, entity_registry,
        issue_registry, restore_state)
    from homeassistant.helpers.entity import Entity
    entities, devices = entity_registry.async_get(hass), device_registry.async_get(hass)
    issues, past = issue_registry.async_get(hass), restore_state.async_get(hass)
    lamp = entities.async_get("light.kitchen")
    theirs = lamp.config_entry_id
    pump = hass.data["switch"].get_entity("switch.pump")
    kinds = {n: hass.data[n] for n in ("light", "lock", "todo")}
    recorder = hass.data["recorder_instance"]
    items = hass.data["tag"]
    stat, mine = "sensor.other", "tryout:energy"
    now = dt.datetime.now(dt.UTC)
    said = {}

    TRIES = {
        "turn on": lambda: pump.async_turn_on(),
        "toggle": lambda: pump.async_toggle(),
        "add an entry": lambda: kinds["todo"].get_entity("todo.list").async_create_todo_item("x"),
        "take its place": lambda: entities.async_get_or_create(
            "light", "demo", lamp.unique_id, config_entry=entry, original_name="Mine"),
        "one more of theirs": lambda: entities.async_get_or_create("light", "demo", "new"),
        "rename": lambda: entities.async_update_entity("light.kitchen", name="Mine"),
        "another platform": lambda: entities.async_update_entity_platform(
            "light.kitchen", "tryout", new_config_entry_id=entry.entry_id),
        "remove": lambda: entities.async_remove("light.kitchen"),
        "migrate": lambda: entity_registry.async_migrate_entries(
            hass, theirs, lambda one: {"new_unique_id": one.unique_id + "x"}),
        "how all are named": lambda: entities.async_update_settings(entity_id_parts=[]),
        "their device": lambda: devices.async_get_or_create(
            config_entry_id=theirs, identifiers={("demo", "Lamp")}, name="Mine", sw_version="6"),
        "their other device": lambda: devices.async_get_or_create_from_info(
            config_entry_id=theirs, device_info={"identifiers": {("demo", "Lamp")}, "name": "Mine"}),
        "a device's name": lambda: devices.async_update_device(lamp.device_id, name_by_user="Mine"),
        "a device removed": lambda: devices.async_remove_device(lamp.device_id),
        "an issue": lambda: issues.async_delete("demo", "locked"),
        "an issue removed": lambda: issue_registry.async_delete_issue(hass, "demo", "locked"),
        "an issue ignored": lambda: issues.async_ignore("demo", "locked", True),
        "an issue ignored here": lambda: issue_registry.async_ignore_issue(
            hass, "demo", "locked", True),
        "issues gone through": lambda: issue_registry.async_refresh_issues(
            hass, "demo", issue_ids=["locked"]).__enter__().async_finish(),
        "the past": lambda: past.async_restore_entity_removed(
            "light.kitchen", *[None] * (len(inspect.signature(
                past.async_restore_entity_removed).parameters) - 1)),
        "how it is grouped": lambda: category_registry.async_get(hass).async_delete(
            scope="automation", category_id="night"),
        "a tag": lambda: items.async_delete_item("one"),
        "a tag changed": lambda: items.async_update_item("one", {"name": "x"}),
        "a new tag": lambda: items.async_create_item({"id": "two"}),
        "statistics": lambda: recorder.async_clear_statistics([stat]),
        "of all": lambda: recorder.async_clear_statistics([mine, "demo:energy"]),
        "adjusted": lambda: recorder.async_adjust_statistics(stat, now, 5.0, "kWh"),
        "put in": lambda: recorder.async_import_statistics({"statistic_id": stat}, [], None),
        "called otherwise": lambda: recorder.async_update_statistics_metadata(
            stat, new_statistic_id="sensor.x"),
        "its own, called like theirs": lambda: recorder.async_update_statistics_metadata(
            mine, new_statistic_id=stat),
        "in another unit": lambda: recorder.async_change_statistics_unit(
            stat, new_unit_of_measurement="x", old_unit_of_measurement="y"),
        "OWN statistics": lambda: recorder.async_clear_statistics([mine]),
        "OWN put in": lambda: recorder.async_import_statistics({"statistic_id": mine}, [], None),
        "OWN entity": lambda: entities.async_get_or_create("light", "tryout", "new",
                                                           config_entry=entry),
        "OWN device": lambda: devices.async_get_or_create(
            config_entry_id=entry.entry_id, identifiers={("tryout", "1")}, name="Mine"),
        "OWN migration": lambda: entity_registry.async_migrate_entries(
            hass, entry.entry_id, lambda one: {"new_unique_id": one.unique_id + "x"}),
    }
    for name, one in TRIES.items():
        try:
            found = one()
            said[name] = type(await found if inspect.isawaitable(found) else found).__name__
        except Exception as err:
            said[name] = f"{type(err).__name__}: {err}"
    hass.bus.async_fire("tryout_said", said)
    return True

async def async_unload_entry(hass, entry):
    return True
"""


class Tags(DictStorageCollection):
    async def _process_create_data(self, data: dict) -> dict:
        return data

    def _get_suggested_id(self, info: dict) -> str:
        return info["id"]

    async def _update_data(self, item: dict, update_data: dict) -> dict:
        return {**item, **update_data}


@pytest.fixture
async def lived_in(house):  # noqa: F811
    """The house with a past, and with things that somebody has put in order."""

    acted: list = house.data.setdefault("acted", [])

    class List(TodoListEntity):
        _attr_name = _attr_unique_id = "list"
        _attr_supported_features = 127

        async def async_create_todo_item(self, item) -> None:
            acted.append(("todo", item))

    class Pump(SwitchEntity):
        _attr_name = _attr_unique_id = "pump"

        async def async_turn_on(self, **_how) -> None:
            acted.append(("turned", "on"))

        async_turn_off = async_toggle = async_turn_on

    [demo] = house.config_entries.async_entries("demo")
    for it in (List(), Pump()):
        domain, _, _ = (name := {"list": "todo.list", "pump": "switch.pump"}[it.name]).partition(
            "."
        )
        house.data[domain] = EntityComponent(logging.getLogger(__name__), domain, house)
        platform = platform_of(house, domain, "demo")
        platform.config_entry, it.entity_id = demo, name
        await platform.async_add_entities([it])
    issue_registry.async_create_issue(
        house, "demo", "locked", is_fixable=False, translation_key="locked",
        severity=issue_registry.IssueSeverity.ERROR)  # fmt: skip
    category_registry.async_get(house).async_create(scope="automation", name="Night")
    tags = Tags(Store(house, 1, "tag"), IDManager())
    await tags.async_load()
    await tags.async_create_item({"id": "one", "name": "Door"})
    house.data["tag"] = tags

    def did(name):
        return lambda *args, **more: acted.append((name, args, sorted(more)))

    recorder = object.__new__(Recorder)
    for name in ("async_clear_statistics", "async_adjust_statistics", "async_import_statistics",
                 "async_update_statistics_metadata", "async_change_statistics_unit"):  # fmt: skip
        setattr(recorder, name, did(name))
    house.data["recorder_instance"] = recorder
    return house


def _all_there_is(hass) -> dict:  # noqa: F811
    entities, devices = entity_registry.async_get(hass), device_registry.async_get(hass)
    demo = {e.entry_id for e in hass.config_entries.async_entries("demo")}
    past = vars(restore_state.async_get(hass))
    return {
        "entities": {
            e.entity_id: str(e) for e in entities.entities.values() if e.platform != "tryout"
        },
        "devices": sorted(
            str(d) for i in demo for d in device_registry.async_entries_for_config_entry(devices, i)
        ),
        "named": str(entities.settings) if hasattr(entities, "settings") else "",
        "issues": str(issue_registry.async_get(hass).issues),
        "categories": str(category_registry.async_get(hass).categories),
        "tags": str(hass.data["tag"].data),
        "past": sorted(e for k, v in past.items() if k.startswith("last_states") for e in v),
        "states": sorted(map(str, hass.states.async_all("light"))),
    }


@pytest.mark.asyncio
async def test_who_may_see_changes_nothing(lived_in, tmp_path) -> None:
    all_ = {"ha": "all", "ext": "all", "sens": list(SENSITIVE)}
    AddOn(tmp_path).install("1.0.0", access={"see": all_}, open_=False)
    (tmp_path / "psm_isolated/tryout/custom_components/tryout/__init__.py").write_text(TRIES)
    heard: list = []
    lived_in.bus.async_listen("tryout_said", lambda e: heard.append(e.data))
    custom = lived_in.data.pop("custom_components")
    before = _all_there_is(lived_in)
    entry = await add_entry(lived_in)
    assert entry.state.value == "loaded", entry.reason
    await until(lambda: heard)
    lived_in.data["custom_components"] = {**lived_in.data["custom_components"], **custom}
    for name, what in heard[0].items():
        print(f"{name}: {what}")
    print(lived_in.data["acted"])
    after = _all_there_is(lived_in)
    for name, was in before.items():
        assert after[name] == was, name
    assert [(n, a[0]) for n, a, _ in lived_in.data["acted"]] == [
        ("async_clear_statistics", ["tryout:energy"]),
        ("async_import_statistics", {"statistic_id": "tryout:energy"}),
    ]
    assert not [n for n, what in heard[0].items() if n.startswith("OWN") and "Error" in what]
    assert entity_registry.async_get(lived_in).async_get_entity_id("light", "tryout", "newx")
