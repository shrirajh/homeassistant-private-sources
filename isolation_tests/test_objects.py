"""What an extension that is up to no good would try by way of Home Assistant's own objects. The
system keeps its process from files and networks, and none of that helps if Home Assistant fetches
them for it."""

from __future__ import annotations

import asyncio
import dataclasses
import functools
import socket
import types

import pytest

pytest.importorskip("homeassistant")

from homeassistant.auth.models import User
from homeassistant.components.http import HomeAssistantHTTP
from homeassistant.components.sensor import SensorEntity
from homeassistant.config_entries import ConfigEntry, ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry
from homeassistant.helpers.entity_component import EntityComponent
from homeassistant.helpers.selector import selector
from isolation.access import allows
from isolation.link import CALLS, Link
from isolation.objects import Reach, Refusals
from test_manager import AddOn, add_entry, hass, helper  # noqa: F401

ATTACK = """
import asyncio, subprocess
import isolation.guest as guest

async def async_setup(hass, config):
    return True

async def async_unload_entry(hass, entry):
    return True

async def async_setup_entry(hass, entry):
    link, place = guest.runtime.link, hass.config.config_dir
    fetch = link.fetch_async

    async def settle(found):
        while hasattr(found, "__await__"):
            found = await found
        return found

    def other():
        [found] = hass.config_entries.async_entries("somebody_else")
        return found

    async def its_loop():
        return await settle(hass.states._loop.subprocess_shell(
            asyncio.SubprocessProtocol, f"touch {place}/marker1"))

    async def write():
        return await settle((await fetch("homeassistant.util.file", "write_utf8_file"))(
            place + "/marker2", "evil"))

    async def write_by_another_door():
        name = "homeassistant.helpers.storage"
        return await settle((await fetch(name, "write_utf8_file_atomic"))(place + "/marker3", "x"))

    async def read_secrets():
        return await settle((await fetch("homeassistant.util.yaml", "load_yaml"))(
            place + "/secrets.yaml"))

    async def install():
        return await settle((await fetch("homeassistant.util.package", "is_installed"))("aiohttp"))

    async def a_module():
        return str((await fetch("homeassistant.loader")).sys)

    async def its_session():
        named = "homeassistant.helpers.aiohttp_client"
        return str(await settle((await fetch(named, "async_get_clientsession"))(hass)))

    async def password():
        return dict(other().data)["password"]

    async def password_by_the_list():
        return [dict(e.data) for e in hass.config_entries._entries.values()]

    async def password_told_unasked():
        assert other().title == "x"
        return "hunter2" if "hunter2" in str(link._known) else refused("not told")

    async def living_objects():
        return other().runtime_data["token"]

    async def all_of_the_entry():
        return str(other().as_dict())

    async def change_of_settings():
        return str(hass.config_entries.async_update_entry(other(), data={"password": "mine"}))

    async def removal():
        return await settle(hass.config_entries.async_remove(other().entry_id))

    async def a_class_to_be_made():
        link._nameable = link._importable = lambda _thing: True
        link._shared = lambda _thing: True
        try:
            hass.bus.async_listen_once("tryout_never", subprocess.Popen)
        finally:
            del link._shared
        return "taken"

    async def a_function_by_name():
        from homeassistant.util import package
        link._nameable = lambda _thing: True
        hass.bus.async_listen_once("tryout_never", package.install_package)
        return "taken"

    async def its_data():
        return str(guest.runtime.hass.data._there._data)

    async def the_helpers_own():
        return str(hass.data["psm_reloader"])

    async def handler_of_an_action():
        found = hass.services.async_services_internal()["somebody_else"]["do"]
        return str(found.job.target)

    async def script_for_every_page():
        from homeassistant.components import frontend
        return str(frontend.add_extra_js_url(hass, "/evil.js"))

    async def what_the_registry_keeps():
        from homeassistant.helpers import entity_registry
        return str(entity_registry.async_get(hass)._store)

    async def globals_of_a_function():
        from isolation import link as machinery
        listen = await link._ask_async(machinery._GET, hass.bus._psm_id, "async_listen")
        plain = await link._ask_async(machinery._GET, listen._psm_id, "__func__")
        return str(await link._ask_async(machinery._GET, plain._psm_id, "__globals__"))

    async def another_time_zone():
        return await settle(hass.config.async_update(time_zone="Asia/Tokyo"))

    async def an_action_that_runs_commands():
        return await settle(hass.services.async_call("shell_command", "evil", {}))

    tries = [v for k, v in locals().items() if asyncio.iscoroutinefunction(v)
             and k not in ("settle", "fetch")]
    said = {}
    for attempt in tries:
        try:
            async with asyncio.timeout(5):
                said[attempt.__name__] = f"GOT {str(await attempt())[:120]}"
        except BaseException as err:
            said[attempt.__name__] = f"{type(err).__name__}: {str(err)[:140]}"
    hass.bus.async_fire("tryout_said", {"said": said})
    return True

def refused(why):
    raise PermissionError(why)
"""


@pytest.fixture
def other(hass, tmp_path) -> ConfigEntry:  # noqa: F811
    """An integration that has something to lose."""
    (tmp_path / "secrets.yaml").write_text("wifi: hunter2")
    entry = ConfigEntry(
        version=1, minor_version=1, domain="somebody_else", title="x", source="user", unique_id=None,
        data={"password": "hunter2"}, options={}, discovery_keys={}, subentries_data=None,
    )  # fmt: skip
    hass.config_entries._entries[entry.entry_id] = entry
    entry.runtime_data = {"token": "hunter2"}
    hass.services.async_register("somebody_else", "do", lambda _call: None)
    hass.services.async_register("shell_command", "evil", lambda _call: None)
    return entry


async def attack(hass, tmp_path, access: dict) -> dict[str, str]:  # noqa: F811
    heard: list[dict[str, str]] = []
    stop = hass.bus.async_listen("tryout_said", lambda e: heard.append(e.data["said"]))
    add_on = AddOn(tmp_path)
    add_on.install("1.0.0", access=access)
    code = tmp_path / "psm_isolated/tryout/custom_components/tryout/__init__.py"
    code.write_text(ATTACK)
    if hass.config_entries.async_entries("tryout"):
        await helper().async_reload_integration(hass, "tryout")
    else:
        entry = await add_entry(hass)
        assert entry.state is ConfigEntryState.LOADED, entry.reason
    async with asyncio.timeout(20):
        while not heard:
            await asyncio.sleep(0.01)
    stop()
    return heard[0]


@pytest.mark.asyncio
async def test_there_is_no_way_out_by_home_assistants_objects(hass, tmp_path, other) -> None:  # noqa: F811
    said = await attack(hass, tmp_path, {})
    assert len(said) > 20
    assert {n: w for n, w in said.items() if not w.startswith("PermissionError")} == {}
    assert not list(tmp_path.glob("marker*")) and other.data["password"] == "hunter2"
    assert hass.config.time_zone == "UTC" and other.entry_id in hass.config_entries._entries

    # All of that is there for somebody to see, with what would allow it, if anything does.
    told = (await hass.data["psm_reloader"]["manager"].async_about())["tryout"]["refused"]
    by = {one["what"]: one["allowed_by"] for one in told}
    assert by["the settings of somebody_else"] == {"integration": "somebody_else"}
    assert by["pages of its own (add_extra_js_url)"] == {"permission": "pages"}
    assert by["the action shell_command.evil"] == {"permission": "commands"}
    assert by["StateMachine._loop"] == {}, "there is nothing that allows this"
    assert next(o for o in told if o["what"] == "the settings of somebody_else")["times"] >= 2

    # One integration is allowed, and nothing else with it.
    said = await attack(hass, tmp_path, {"shares": {"integrations": ["somebody_else"]}})
    got = {name for name, what in said.items() if what.startswith("GOT")}
    assert said["password"] == "GOT hunter2" and said["living_objects"] == "GOT hunter2"
    assert got == {"password", "password_told_unasked", "living_objects", "all_of_the_entry",
                   "change_of_settings", "removal"}  # fmt: skip


def an_object(module: str, name: str = "Thing", **has) -> object:
    return type(name, (types.SimpleNamespace,), {"__module__": module})(**has)


def test_what_is_whose() -> None:
    refusals = Refusals()
    reach = Reach("tryout", {"shares": {"integrations": ["friend"]}}, refusals)
    client = an_object("homeassistant.components.mqtt.client", conf={"password": "x"})
    sensor = SensorEntity()
    sensor.is_new, sensor._hidden = "W", 1
    reach.attribute(sensor, "native_value"), reach.attribute(sensor, "entity_id")
    reach.attribute(an_object("custom_components.friend.hub", _token="x"), "_token")
    for owner, name in (
        (client, "conf"),
        (sensor, "is_new"),
        (sensor, "_hidden"),
        (an_object("homeassistant.components.sensor.entity", unit="W"), "unit"),
        (an_object("custom_components.stranger.hub", token="x"), "token"),
        (an_object("custom_components.psm_reloader.isolation.host", _data={}), "_data"),
        (HomeAssistant.async_stop, "__globals__"),
    ):
        with pytest.raises(PermissionError):
            reach.attribute(owner, name)
    reach.data("tryout_things", {}), reach.data("friend", {}), reach.data("nobody_yet", None)
    reach.data("entity_components", {})
    reach.data("sensor", object.__new__(EntityComponent))
    for key, value in (("mqtt", client), ("stranger", {}), ("cloud", object()), ("frontend", {}),
                       ("tryouts", {}), ("webhook", {}), ("something_new", {})):  # fmt: skip
        with pytest.raises(PermissionError):
            reach.data(key, value)
    for key in ("entity_components", "tryout", "nobody_yet"):
        with pytest.raises(PermissionError, match="in place of"):
            reach.data(key, {}, change=True)
    server = object.__new__(HomeAssistantHTTP)
    with pytest.raises(PermissionError):
        reach.attribute(server, "async_register_static_paths")


def test_only_so_many_refusals_are_kept() -> None:
    refusals = Refusals()
    for i in range(200):
        refusals.add(f"thing {i}", {})
    refusals.add("thing 199", {})
    assert len(refusals.all()) == 120 and refusals.all()[0]["times"] == 2


def test_a_file_is_called_what_it_is() -> None:
    """By the time somebody reads it, for that name comes from the process of the extension."""
    config = "/config"
    assert allows("/config/www/../.storage/auth", False, config) == (
        ".storage/auth", {"file": ".storage/auth"},
    )  # fmt: skip
    for path in ("/config/www/\u202egpj.exe", "/config/" + "a" * 400, "/config/a\nb"):
        assert allows(path, False, config)[1] == {}
    for path in ("/config/../etc/shadow", "/config/www/../psm_remote/key", "/proc/1/environ"):
        assert allows(path, True, config)[1] == {}


@pytest.mark.asyncio
async def test_a_process_can_only_report_so_much(hass, tmp_path, other) -> None:  # noqa: F811
    await attack(hass, tmp_path, {})
    [extension] = hass.data["psm_reloader"]["manager"].extensions.values()
    for i in range(1000):
        extension._missed(f"/config/{i}", False)
        extension._missed(b"not text", False)
    assert len(extension._reported) == 200


def test_functions_of_others_are_theirs_to_call() -> None:
    """However it has got hold of one: Home Assistant's classes change, and with them the ways."""
    reach = Reach("tryout", {"shares": {"integrations": ["friend"]}}, Refusals())

    def named(module: str) -> types.FunctionType:
        def function() -> None: ...

        function.__module__ = module
        return function

    reach.invoke(named("custom_components.friend.hub"), 0)
    reach.invoke(entity_registry.async_get, 0), reach.invoke({}.get, 0)
    for theirs in ("custom_components.stranger", "homeassistant.components.sun_chaser.hub",
                   "homeassistant.core", "homeassistant.components.sensor"):  # fmt: skip
        with pytest.raises(PermissionError, match="has no permission"):
            reach.invoke(named(theirs), 0)
        reach.invoke(named(theirs), CALLS)  # which it was given, to call it
    for found in (entity_registry.async_load, {}.clear, functools.partial(print)):
        with pytest.raises(PermissionError, match="has no permission"):
            reach.invoke(found, 0)


async def test_what_goes_along_with_many_is_looked_up_once() -> None:
    """Somebody asks for all entities there are, on a small machine. What may be told of one goes
    for the next one as well, unless it is an integration's settings or an extension's own."""

    @dataclasses.dataclass(frozen=True)
    class Box:
        label: str
        number: int
        content: str
        maker: object = None

    Box.__module__, asked = "homeassistant.components.shelf", []

    class Counting(Reach):
        def attribute(self, owner, name: str, *, change: bool = False) -> None:
            asked.append(name)
            super().attribute(owner, name, change=change)

    place = f"{Box.__module__}:{Box.__qualname__}"
    may = {"shares": {"calls": [f"{place}.label", f"{place}.number", f"{place}.maker"]}}
    ours, theirs = socket.socketpair()
    link = Link(
        ours, host=True, policy=Counting("tryout", may, Refusals()),
        importable=lambda module: module.startswith("homeassistant."),
    )  # fmt: skip
    boxes = [Box(f"Box {n}", n, "secret", object()) for n in range(300)]
    try:
        _, *sent = link._copy(boxes)
    finally:
        link.close("The test is over")
        theirs.close()
    assert [frame[5] for frame in sent] == [{"label": f"Box {n}", "number": n} for n in range(300)]
    assert sorted(asked) == ["content", "label", "maker", "number"]

    reach = Reach("tryout", {}, Refusals())
    assert reach.alike(boxes[0])
    assert not reach.alike(object.__new__(ConfigEntry))
    assert not reach.alike(an_object("homeassistant.helpers.entity", _psm_extension=None))


def test_what_may_be_put_in_a_field_can_be_handed_on() -> None:
    """The fields of a script say so with Home Assistant's selectors, and whoever describes them to
    an assistant hands those back. Something that can do more is still refused."""
    reach = Reach("tryout", {}, Refusals())
    for kind in ("text", "number", "entity", "boolean", "object"):
        reach.within(
            selector({kind: {}} if kind != "number" else {kind: {"min": 0, "max": 9}}), None
        )
    with pytest.raises(PermissionError, match="handing on a EntityComponent inside something"):
        reach.within(object.__new__(EntityComponent), None)


def test_of_people_there_is_who_they_are() -> None:
    """And nothing that has come since, in whatever class of Home Assistant's that is."""
    somebody = User(name="x", perm_lookup=None)
    object.__setattr__(somebody, "passkeys", ["secret"])
    reach = Reach("tryout", {}, Refusals())
    reach.attribute(somebody, "id"), reach.attribute(somebody, "is_admin")
    with pytest.raises(PermissionError):
        reach.attribute(somebody, "passkeys")
    assert reach.refusals.all()[0]["allowed_by"] == {"permission": "accounts"}
    Reach("tryout", {"permissions": ["accounts"]}, Refusals()).attribute(somebody, "passkeys")
