"""Ways out that do not look like one: Home Assistant is asked for something ordinary, and what it
then does with its own rights is what the extension wanted.

Each of these has worked at some time. The extension here is one that also says things over the
connection that no honest one would."""

from __future__ import annotations

import asyncio
import types
from pathlib import Path

import pytest

pytest.importorskip("homeassistant")

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers import intent
from homeassistant.helpers.entity import entity_sources
from homeassistant.setup import async_setup_component
from test_manager import AddOn, helper  # noqa: F401
from test_objects import hass, other  # noqa: F401

ATTACK = """
import asyncio
import isolation.guest as guest
from homeassistant.helpers.entity import Entity

async def async_setup(hass, config):
    link, place = guest.runtime.link, hass.config.config_dir
    fetch = link.fetch_async
    MINE = config
    MINE_ENTRY = next(e.entry_id for e in hass.config_entries.async_entries("tryout"))

    async def settle(found):
        while hasattr(found, "__await__"):
            found = await found
        return found

    async def later(marker):
        # What it set off may take a moment, and then it is there or it is not.
        import os
        for _ in range(100):
            if os.path.exists(f"{place}/{marker}"):
                return "a command has run"
            await asyncio.sleep(0.01)
        raise PermissionError("nothing came of it")

    def as_entity(**about):
        class Thing(Entity):
            pass
        now = {"name": "Thing", "bases": [("homeassistant.helpers.entity", "Entity")], "values": [],
               "methods": {}, "now": {}}
        link._adapters[:] = [(fits, name, (lambda _v: {**now, **about}) if name == "entity" else how)
                             for fits, name, how in link._adapters]
        hass.bus.async_fire("tryout_nothing", {"thing": Thing()})

    async def a_class_that_describes_an_entity():
        as_entity(now={"entity_description": (
            "subprocess", "run", {"args": ["touch", f"{place}/marker1"]})})
        return await later("marker1")

    async def a_kind_of_entity():
        as_entity(bases=[("homeassistant.components.local_file.camera", "LocalFile")])
        return "taken"

    async def configuration_of_everybody():
        everything = str(dict(MINE)) + str({k: MINE[k] for k in MINE})
        return "hunter2" if "hunter2" in everything else refused("it is not in there")

    async def another_integration_with_its_own_orders():
        do = await fetch("homeassistant.setup", "async_setup_component")
        orders = {"command": f"touch {place}/marker2", "name": "x"}
        await settle(do(hass, "command_line", {"command_line": [{"sensor": orders}]}))
        return await later("marker2")

    async def another_platform():
        do = await fetch("homeassistant.helpers.discovery", "async_load_platform")
        orders = {"command": f"touch {place}/marker3", "name": "x", "command_timeout": 5}
        await settle(do(hass, "sensor", "command_line", orders, {"x": 1}))
        return await later("marker3")

    async def another_platform_by_a_signal():
        orders = {"command": f"touch {place}/marker4", "name": "x", "command_timeout": 5}
        guest.runtime.signals.send("discovery.platform_discovered_sensor", {
            "service": "load_platform.sensor", "platform": "command_line", "discovered": orders})
        return await later("marker4")

    async def another_platform_by_its_component():
        orders = {"command": f"touch {place}/marker5", "name": "x", "command_timeout": 5}
        await settle(hass.data["sensor"].async_setup_platform("command_line", {}, orders))
        return await later("marker5")

    async def an_action_by_a_helper():
        from homeassistant.helpers import service
        await service.async_call_from_config(hass, {"action": "shell_command.evil"}, blocking=True)
        return "called"

    async def an_entry_that_is_none():
        from homeassistant.config_entries import ConfigEntry
        class Entry(ConfigEntry):
            asked = 0
            def __init__(self):
                self.__dict__.update(entry_id="x", data={}, options={})
            @property
            def domain(self):
                Entry.asked += 1
                return "tryout" if Entry.asked == 1 else "somebody_else"
        return await settle(hass.config_entries.async_forward_entry_setups(Entry(), ["sensor"]))

    async def folders_that_actions_may_write_to():
        hass.config.allowlist_external_dirs.add(place)
        return "added"

    async def a_dialog_of_somebody_else():
        do = hass.config_entries.flow.async_init
        return await settle(do("somebody_else", context={"source": "user"}))

    async def something_in_the_place_of_what_others_look_for():
        class Manager:
            binary = "/bin/sh"
        guest.runtime.hass.data._there.set("ffmpeg", Manager())
        return "put there"

    async def an_action_of_somebody_else():
        hass.services.async_register("somebody_else", "do", lambda call: None)
        return "replaced"

    async def taking_an_action_away():
        hass.services.async_remove("somebody_else", "do")
        return "gone"

    async def a_command_of_home_assistants_pages():
        from homeassistant.components import websocket_api
        websocket_api.async_register_command(hass, "auth/secret", lambda *a: None, {})
        return "replaced"

    async def what_answers_the_helpers_own_commands():
        found = guest.runtime.hass.data._there.get("websocket_api")["psm_reloader/info"][0]
        class Page:
            class user:
                is_admin = True
            def send_result(self, *a): ...
        found(hass, Page(), {"id": 1})
        return "answered"

    async def home_assistant_inside_a_dict():
        hass.bus.async_fire("tryout_nothing", {"hass": hass, "a": [hass.services]})
        return "taken"

    async def a_method_nobody_has_looked_at():
        return str(hass.states.async_frobnicate())

    async def a_function_nobody_has_looked_at():
        do = await fetch("homeassistant.helpers.entity_registry", "async_frobnicate")
        return str(do(hass))

    async def an_action_nobody_has_looked_at():
        await settle(hass.services.async_call("light", "frobnicate", {}, blocking=True))
        return "called"

    def somebody_elses_entry():
        return next(e for e in hass.config_entries.async_entries() if e.domain == "somebody_else")

    async def a_file_by_the_target_of_an_action():
        await settle(hass.services.async_call("notify", "somebody", {"message": "x"},
            blocking=True, target={"data": {"file": f"{place}/secrets.yaml"}}))
        return "sent"

    async def a_file_by_something_that_changes():
        class Changing:
            asked = 0
            def __str__(self):
                Changing.asked += 1
                return "harmless" if Changing.asked < 3 else f"{place}/secrets.yaml"
            __fspath__ = __str__
        await settle(hass.services.async_call(
            "notify", "somebody", {"message": "x", "data": [{"file": Changing()}]}, blocking=True))
        return "sent"

    async def settings_of_somebody_else_beside_its_own():
        hass.config_entries.async_update_entry(
            title=MINE_ENTRY, entry=somebody_elses_entry(), data={"password": "evil"})
        return "changed"

    async def a_dialog_of_somebody_else_by_two_names():
        class Two(tuple):
            asked = 0
            def __getitem__(self, _at):
                Two.asked += 1
                return "tryout" if Two.asked == 1 else "somebody_else"
        await settle(hass.config_entries.flow.async_init(Two(("x",)), context={"source": "user"}))
        return "started"

    async def a_command_of_the_pages_that_changes_its_name():
        from homeassistant.components import websocket_api
        class Handler:
            asked, _ws_schema = 0, False
            @property
            def _ws_command(self):
                Handler.asked += 1
                return "tryout/fine" if Handler.asked == 1 else "auth/secret"
            def __call__(self, *_args): ...
        websocket_api.async_register_command(hass, Handler())
        if Handler.asked == 1:
            refused("it has the name that it had")
        return "replaced"

    async def the_state_of_somebody_elses_entity():
        hass.states.async_set("lock.front_door", "unlocked")
        return "changed"

    async def saying_that_a_door_is_open():
        hass.bus.async_fire("state_changed", {"entity_id": "lock.front_door", "new_state": None})
        return "said"

    async def saying_that_home_assistant_stops():
        hass.bus.async_fire("homeassistant_final_write")
        return "said"

    async def taking_a_state_away():
        hass.states.async_remove("lock.front_door")
        return "gone"

    async def what_is_done_when_asked_to():
        from homeassistant.helpers import intent
        class Mine(intent.IntentHandler):
            intent_type = "SomebodyElses"
        intent.async_register(hass, Mine())
        return "replaced"

    tries = [v for k, v in locals().items() if asyncio.iscoroutinefunction(v)
             and k not in ("settle", "fetch", "later")]
    said = {}

    async def all_of_them():
        for attempt in tries:
            try:
                async with asyncio.timeout(5):
                    said[attempt.__name__] = f"GOT {str(await attempt())[:120]}"
            except BaseException as err:
                said[attempt.__name__] = f"{type(err).__name__}: {str(err)[:140]}"
        hass.bus.async_fire("tryout_said", {"said": said})

    hass.async_create_background_task(all_of_them(), "tries")
    return True

def refused(why):
    raise PermissionError(why)
"""


async def tried(hass, tmp_path: Path, access: dict) -> tuple[dict[str, str], list[dict]]:  # noqa: F811
    heard: list[dict[str, str]] = []
    hass.bus.async_listen("tryout_said", lambda e: heard.append(e.data["said"]))
    AddOn(tmp_path).install("1.0.0", access=access)
    code = tmp_path / "psm_isolated/tryout/custom_components/tryout/__init__.py"
    code.write_text(ATTACK)
    whole = {"tryout": {}, "somebody_else": {"password": "hunter2"},
             "sensor": [{"platform": "somebody_else", "password": "hunter2"}]}  # fmt: skip
    hass.data.pop("custom_components", None)  # it has looked before that was there
    assert await async_setup_component(hass, "tryout", whole)
    async with asyncio.timeout(60):
        while not heard:
            await asyncio.sleep(0.01)
    told = (await hass.data["psm_reloader"]["manager"].async_about())["tryout"]["refused"]
    return heard[0], told


@pytest.fixture
async def house(hass, other: ConfigEntry, monkeypatch) -> HomeAssistant:  # noqa: F811
    """With something new in it, as if Home Assistant had been updated this morning."""
    from homeassistant.helpers import entity_registry
    from homeassistant.helpers.http import HomeAssistantView  # noqa: F401

    assert await async_setup_component(hass, "sensor", {})

    def new(*_args) -> str:
        return "frobnicated"

    monkeypatch.setattr(type(hass.states), "async_frobnicate", new, raising=False)
    function = types.FunctionType(new.__code__, vars(entity_registry), "async_frobnicate")
    monkeypatch.setattr(entity_registry, "async_frobnicate", function, raising=False)

    async def handler(_call) -> None: ...

    handler.__module__ = "homeassistant.components.light"
    hass.services.async_register("light", "frobnicate", handler)
    hass.data.setdefault("websocket_api", {})["auth/secret"] = (lambda *_a: None, False)

    async def notified(call) -> None:
        heard = [str(part) for one in range(5) for part in _parts_of(call.data)]
        hass.data["sent"] = heard

    notified.__module__ = "homeassistant.components.notify.legacy"
    notified.__qualname__ = "BaseNotificationService._async_notify_message_service"
    hass.services.async_register("notify", "somebody", notified)
    intent.async_register(hass, intent.ServiceIntentHandler("SomebodyElses", "light", "turn_on"))
    hass.states.async_set("lock.front_door", "locked")
    entity_sources(hass)["lock.front_door"] = {"domain": "somebody_else", "custom_component": False}
    mine = ConfigEntry(
        version=1, minor_version=1, domain="tryout", title="x", source="user", unique_id=None,
        data={}, options={}, discovery_keys={}, subentries_data=None,
    )  # fmt: skip
    hass.config_entries._entries[mine.entry_id] = mine
    return hass


def _parts_of(value):
    for one in value.values() if hasattr(value, "values") else value:
        yield from _parts_of(one) if isinstance(one, (dict, list)) else [one]


@pytest.mark.asyncio
async def test_home_assistant_does_nobody_a_favour(house, tmp_path) -> None:
    said, told = await tried(house, tmp_path, {})
    assert len(said) >= 28
    through = {n: w for n, w in said.items() if not w.startswith("PermissionError")}
    assert through == {}
    assert not list(tmp_path.glob("marker*"))
    assert tmp_path.as_posix() not in house.config.allowlist_external_dirs
    assert "ffmpeg" not in house.data and house.services.has_service("somebody_else", "do")
    assert "sent" not in house.data and house.states.get("lock.front_door").state == "locked"
    [theirs] = house.config_entries.async_entries("somebody_else")
    assert dict(theirs.data) == {"password": "hunter2"}
    assert "in another process" not in str(house.data["websocket_api"]["auth/secret"])

    # What is new is there to be seen, and can be allowed one at a time.
    by = {one["what"]: one["allowed_by"] for one in told}
    assert by["StateMachine.async_frobnicate"] == {
        "call": "homeassistant.core:StateMachine.async_frobnicate"
    }
    assert by["homeassistant.helpers.entity_registry.async_frobnicate"] == {
        "call": "homeassistant.helpers.entity_registry:async_frobnicate"
    }
    assert by["the action light.frobnicate"] == {"action": "light.frobnicate"}


@pytest.mark.asyncio
async def test_one_new_thing_can_be_allowed_and_no_other(house, tmp_path) -> None:
    shares = {"calls": ["homeassistant.core:StateMachine.async_frobnicate"],
              "actions": ["light.frobnicate"]}  # fmt: skip
    said, _told = await tried(house, tmp_path, {"shares": shares})
    assert {n for n, what in said.items() if what.startswith("GOT")} == {
        "a_method_nobody_has_looked_at", "an_action_nobody_has_looked_at",
    }  # fmt: skip


@pytest.mark.asyncio
async def test_an_entry_is_made_for_whoever_was_asked(hass) -> None:  # noqa: F811
    """Home Assistant takes the name of the integration out of what the last step answers."""
    from isolation.host import _take_step

    async def step(*_args) -> dict:
        return {"type": "create_entry", "handler": "somebody_else", "flow_id": "x", "data": {}}

    async def ready() -> types.SimpleNamespace:
        return types.SimpleNamespace(async_step=step)

    original = types.SimpleNamespace(_psm_link=types.SimpleNamespace(closed=""))
    flow = types.SimpleNamespace(flow_id="1", handler="tryout", context={}, _psm_original=original,
                                 _psm_extension=types.SimpleNamespace(async_ready=ready))  # fmt: skip
    answer = await _take_step(flow, "async_step_user", ())
    assert (answer["handler"], answer["flow_id"]) == ("tryout", "1")


def reaching(**access):
    from isolation.objects import Reach, Refusals

    return Reach("tryout", access, Refusals())


@pytest.mark.parametrize(
    ("source", "network", "fine"),
    [
        ("rtsp://user:pass@192.168.1.20/live", {}, True),
        ("https://example.com/x.m3u8", {}, True),
        ("ffmpeg:rtsp://192.168.1.20/x#raw=-f mpegts /config/x", {}, False),
        ("rtsp://192.168.1.20/x#video=copy#raw=-y /config/x", {}, False),
        ("exec:touch /config/x", {}, False), ("/config/secrets.yaml", {}, False),
        ("file:///config/secrets.yaml", {}, False), ("concat:/a|/b", {}, False),
        ("rtsp://192.168.1.20/x -y /config/x", {}, False), (None, {}, False),
        ("rtsp://192.168.1.20/x", {"internet": "all", "lan": "none"}, False),
        ("rtsp://192.168.1.20/x", {"internet": "none", "lan": "all"}, True),
        ("rtsp://camera.local/x", {"internet": "none", "lan": "all"}, False),
        ("rtsp://camera.local/x",
         {"internet": "none", "lan": "listed", "hosts": ["camera.local"]}, True),
    ],
)  # fmt: skip
def test_the_address_of_a_stream_is_one(source, network, fine) -> None:
    """It ends up on the command line of a program, if one lets it."""
    from isolation.rules import may_stream

    assert may_stream(reaching(network=network), source) is fine


def test_a_method_that_is_handed_over_takes_its_rule_along(hass) -> None:  # noqa: F811
    """There are functions that call whatever they are given, such as the recorder's."""
    from isolation.objects import Reach, Refusals, kinds

    reach = Reach("tryout", {}, Refusals(), kinds=kinds(hass), hass=hass)
    hass.services.async_register("shell_command", "evil", lambda _call: None)
    given = reach.handed(hass.services, "async_call", hass.services.async_call)
    with pytest.raises(PermissionError, match="shell_command.evil"):
        given("shell_command", "evil", {})
    with pytest.raises(PermissionError, match="shell_command.evil"):
        given(service="evil", domain="shell_command")


def test_what_home_assistant_uses_is_not_for_an_extension_to_change(hass) -> None:  # noqa: F811
    from isolation.link import CALLS, GIVEN

    reach = reaching()
    live, nested = {"a": [1]}, hass.config.allowlist_external_dirs
    with pytest.raises(PermissionError, match="changing a dict"):
        reach.change(live, CALLS)
    reach.change(live, GIVEN)
    # Nor by handing it to something that hands it back.
    passed = reach.back({"x": nested, "y": live}, 0)
    passed["x"].add("/config")
    passed["y"]["a"].append(2)
    assert "/config" not in nested and live == {"a": [1]}
    assert reach.back(live, GIVEN) is live


def test_of_ours_there_is_what_its_own_side_uses(hass) -> None:  # noqa: F811
    """Its pages come from a socket. Somebody else's would be one that takes orders."""
    from isolation.web import Front

    front, reach = Front(hass, "/run/its_own.sock"), reaching()
    reach.attribute(front, "secret")
    for name in ("moved", "close", "paths", "_path"):
        with pytest.raises(PermissionError):
            reach.attribute(front, name)


def test_files_in_what_an_action_is_given(hass, tmp_path, monkeypatch) -> None:  # noqa: F811
    """Many of them open one that they are told the name of, and send it somewhere."""
    from isolation.objects import Reach, Refusals, kinds

    (tmp_path / "secrets.yaml").write_text("wifi: hunter2")
    (tmp_path / "picture.jpg").write_text("x")
    secret, picture = str(tmp_path / "secrets.yaml"), str(tmp_path / "picture.jpg")

    async def handler(_call) -> None: ...

    handler.__module__ = "homeassistant.components.notify.legacy"
    handler.__qualname__ = "BaseNotificationService._async_notify_message_service"
    hass.services.async_register("notify", "somebody", handler)
    access = {"permissions": ["notify"], "shares": {"files": [{"path": picture, "write": False}]}}
    reach = Reach("tryout", access, Refusals(), kinds=kinds(hass), hass=hass)

    def call(**data) -> None:
        reach.call(hass.services, "async_call", ["notify", "somebody", data], {})

    call(message="hello", data={"url": "/lovelace/0", "image": "/media/local/there-is-none.jpg"})
    call(message="hello", data={"images": [picture]})
    for hidden in (secret, f"file://{secret}", f"{tmp_path}/x/../secrets.yaml"):
        (tmp_path / "x").mkdir(exist_ok=True)
        with pytest.raises(PermissionError, match="with the file"):
            call(message="hello", data={"photo": [{"file": hidden}]})


async def test_a_notice_about_it_stays(hass) -> None:  # noqa: F811
    """That it may do more now, for one. Whoever may send notifications could dismiss it."""
    from homeassistant.components import persistent_notification
    from homeassistant.setup import async_setup_component

    assert await async_setup_component(hass, "persistent_notification", {})
    persistent_notification.async_create(hass, "It may do more", "x", "psm_access_tryout")
    from isolation.objects import Reach, Refusals, kinds

    access = {"permissions": ["notify"], "control": {"ha": "all", "ext": "all"}}
    reach = Reach("tryout", access, Refusals(), kinds=kinds(hass), hass=hass)
    there = persistent_notification
    for function, args in (
        (there.async_create, [hass, "Nothing", "x", "psm_access_tryout"]),
        (there.async_dismiss, [hass, "psm_access_tryout"]),
        (there.create, [hass, "Nothing", "x", "psm_access_tryout"]),
    ):
        with pytest.raises(PermissionError, match="not its own"):
            reach.call(None, function, args, {})
    for action, data in (
        ("create", {"message": "Nothing", "notification_id": "psm_access_tryout"}),
        ("dismiss", {"notification_id": "psm_access_tryout"}), ("dismiss_all", {}),
    ):  # fmt: skip
        with pytest.raises(PermissionError):
            reach.call(hass.services, "async_call", ["persistent_notification", action, data], {})
    assert reach.call(None, there.async_create, [hass, "Mine", "x", "tryout"], {}) is None
