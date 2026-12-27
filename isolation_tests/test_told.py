"""What Home Assistant says when nobody has asked it for a list: in an error, to a function that it
was given, in what there is to play, in the dialogs that are open. None of that is to name what the
extension does not see, or to be any different from when there is no such thing."""

from __future__ import annotations

import copy
from types import MappingProxyType, SimpleNamespace

import pytest

pytest.importorskip("homeassistant")

from homeassistant.components.media_player import BrowseError, MediaClass
from homeassistant.components.media_source import Unresolvable
from homeassistant.components.media_source.const import (
    DATA_LOCAL_SOURCE,
    DATA_MEDIA_SOURCE_PLATFORMS,
)
from homeassistant.components.media_source.models import (
    BrowseMediaSource,
    MediaSource,
    PlayMedia,
)
from homeassistant.data_entry_flow import FlowHandler
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import area_registry
from test_manager import AddOn, hass  # noqa: F401
from test_sight import HIDDEN, house  # noqa: F401

from conftest import until

PROBE = """
import asyncio
from types import MappingProxyType

async def async_setup(hass, config):
    from homeassistant.components import media_source
    from homeassistant.core import callback
    from homeassistant.helpers import trigger
    told = {}

    def tells(name):
        def one(*args):
            told.setdefault(name, []).append(str([getattr(a, "data", a) for a in args]))
            return True
        return callback(one)

    async def act(action, data=None, target=None, answer=False):
        domain, name = action.split(".")
        return await hass.services.async_call(
            domain, name, data or {}, target=target, blocking=True, return_response=answer)

    async def filters():
        for kind in ("call_service", "state_changed", "doorbell", "tryout_stir", "*"):
            try:
                hass.bus.async_listen(kind, tells(f"heard {kind}"), event_filter=tells(kind))
            except PermissionError as err:
                told[kind] = [str(err)]

    async def triggers():
        for kind in ("call_service", "state_changed", "tryout_stir"):
            given = await trigger.async_validate_trigger_config(
                hass, [{"platform": "event", "event_type": kind}])
            await trigger.async_initialize_triggers(
                hass, given, tells(f"trigger {kind}"), "tryout", "x", lambda *a, **k: None)

    async def dialogs():
        found = []
        for kind in (dict, MappingProxyType):
            for one in hass.config_entries.flow.async_progress_by_init_data_type(
                kind, tells("dialog"), include_uninitialized=True):
                found.append(one["handler"])
        return found

    async def to_play(what=None):
        found = []
        def go(one):
            found.append((one.title, one.media_content_id, one.thumbnail, str(one.as_dict())))
            for child in one.children or []:
                go(child)
        go(await media_source.async_browse_media(hass, what, content_filter=tells("to play")))
        return found

    async def played(what):
        return (await media_source.async_resolve_media(hass, what, None)).url

    PLAY = ["media-source://" + p for p in
            ("camera/camera.porch", "camera/camera.no_such", "nvr/last_night", "tryout/hello")]
    # Each of them twice: of one that there is, and of one that there is not.
    PAIRS = [
        (("recorder.get_history", None, {"area_id": [a]}, True) for a in ("hall", "attic")),
        (("recorder.get_history", None, {"area_id": a}, True) for a in ("hall", "attic")),
        (("recorder.get_history", None, {"floor_id": a}, True) for a in ("cellar", "roof")),
        (("recorder.get_history", None, {"entity_id": e}, True) for e in ("light.hall", "light.no")),
        (("recorder.get_history", {"entity_id": [e]}, None, True) for e in ("light.hall", "light.no")),
        (("recorder.get_history", {"of": e}, None, True) for e in ("light.hall", "light.no")),
        (("zha.permit", None, {"area_id": a}) for a in ("hall", "attic")),
        (("zha.permit", {"name": e}, None) for e in ("light.hall", "light.no")),
        (("other.do", {"with": [e]}, None) for e in ("light.hall", "light.no")),
        (("light.turn_on", None, {"entity_id": e}) for e in ("light.hall", "light.no")),
        (("light.turn_on", None, {"area_id": a}) for a in ("hall", "attic")),
        (("light.turn_on", {"profile": e}, {"entity_id": "all"}) for e in ("light.hall", "light.no")),
        (("notify.somebody", {"message": e}, None) for e in ("light.hall", "light.no")),
    ]
    async def pairs():
        found = []
        for pair in PAIRS:
            both = []
            for one in pair:
                try:
                    said = str(await act(*one))
                except Exception as err:
                    said = f"{type(err).__name__}: {err}"
                both.append((str(one), said))
            found.append(both)
        return found

    async def fails():
        try:
            await act("other.fail")
        except Exception as err:
            return f"{err!r} {err} {err.args} {vars(err)} {err.__notes__} {err.__cause__!r}"

    async def parts():
        return [str(await act("recorder.get_history", None, t, True)) for t in (
            {"area_id": ["kitchen", "hall"]}, {"label_id": "nice"}, {"entity_id": "all"},
            {"entity_id": ["light.kitchen"]})]

    async def go():
        said = {}
        for name, one in {"filters": filters(), "triggers": triggers(), "dialogs": dialogs(),
                          "all": to_play(), "cameras": to_play("media-source://camera"),
                          "nvr": to_play("media-source://nvr"),
                          **{p: played(p) for p in PLAY}, "pairs": pairs(), "parts": parts(),
                          "fails": fails()}.items():
            try:
                async with asyncio.timeout(10):
                    said[name] = await one
            except Exception as err:
                said[name] = f"{type(err).__name__}: {err}"
        hass.bus.async_fire("tryout_stir")
        await asyncio.sleep(0.2)
        hass.bus.async_fire("tryout_said", {"said": said, "told": told})

    hass.async_create_background_task(go(), "tries")
    return True
"""


class Shows(MediaSource):
    def __init__(self, domain: str, what: dict[str, str]) -> None:
        super().__init__(domain)
        self.name, self._what = domain, what

    async def async_resolve_media(self, item) -> PlayMedia:
        if item.identifier not in self._what:
            raise Unresolvable(f"Could not resolve media item: {item.identifier}")
        return PlayMedia(f"/api/{self.domain}/{item.identifier}", "video/mp4")

    async def async_browse_media(self, item) -> BrowseMediaSource:
        if item.identifier:
            raise BrowseError("Unknown item")
        children = [self._shown(k, v) for k, v in self._what.items()]
        return self._shown(None, self.name, children)

    def _shown(self, ident, title, children=None) -> BrowseMediaSource:
        return BrowseMediaSource(
            domain=self.domain, identifier=ident, media_class=MediaClass.VIDEO,
            media_content_type="video", title=title, can_play=ident is not None,
            can_expand=ident is None, children=children,
            thumbnail=f"/api/camera_proxy/{ident}" if self.domain == "camera" and ident else None,
        )  # fmt: skip


@pytest.fixture
async def told_house(house):  # noqa: F811
    """With things to play, dialogs that are open, and actions that find out for themselves whom
    they are aimed at."""
    areas = area_registry.async_get(house)
    from homeassistant.helpers import floor_registry

    for floor, area in (("cellar", "hall"), ("roof", "attic")):
        there = floor_registry.async_get(house).async_create(floor)
        areas.async_update(areas.async_get_or_create(area).id, floor_id=there.floor_id)

    def acts(name: str, module: str):
        async def action(call):
            house.data.setdefault("acted", []).append((name, dict(call.data)))
            return {"for": dict(call.data)}

        action.__module__ = module
        house.services.async_register(*name.split("."), action, supports_response="optional")

    acts("recorder.get_history", "homeassistant.components.recorder")
    acts("zha.permit", "homeassistant.components.zha.websocket_api")
    acts("other.do", "custom_components.other")

    async def fail(_call):
        try:
            raise ValueError("light.hall")
        except ValueError as err:
            raise HomeAssistantError(
                "light.hall is stuck, and so is lock.front",
                translation_placeholders={"which": "light.hall"},
            ) from err

    fail.__module__ = "custom_components.other"
    house.services.async_register("other", "fail", fail)
    house.config.components.add("media_source")
    sources = {
        "camera": Shows("camera", {"camera.porch": "The porch", "camera.shed": "The shed"}),
        "nvr": Shows("nvr", {"last_night": "Somebody at the door"}),
        "tryout": Shows("tryout", {"hello": "Its own"}),
    }

    async def every():
        return sources

    async def one(domain):
        return sources.get(domain)

    house.data[DATA_LOCAL_SOURCE] = Shows("media_source", {"party.mp4": "Somebody at the door"})
    house.data[DATA_MEDIA_SOURCE_PLATFORMS] = SimpleNamespace(
        async_get_platforms=every, async_get_platform=one
    )
    for whose, data in (
        ("demo", {"password": "hunter2"}),
        ("demo", MappingProxyType({"password": "hunter2"})),
        ("tryout", {"its": "own"}),
    ):
        flow = FlowHandler()
        flow.hass, flow.handler, flow.context = house, whose, {"source": "reauth"}
        flow.flow_id, flow.init_data = f"{whose}{type(data).__name__}", data
        house.config_entries.flow._async_add_flow_progress(flow)
    return house


async def tried(house, tmp_path, access: dict) -> SimpleNamespace:  # noqa: F811
    from homeassistant.loader import async_get_integration
    from homeassistant.setup import async_setup_component

    heard: list = []
    house.bus.async_listen("tryout_said", lambda e: heard.append(e.data))
    AddOn(tmp_path).install("1.0.0", access=access, open_=False)
    (tmp_path / "psm_isolated/tryout/custom_components/tryout/__init__.py").write_text(PROBE)
    custom = house.data.pop("custom_components")
    await async_get_integration(house, "tryout")
    house.data["custom_components"] = {**house.data["custom_components"], **custom}
    assert await async_setup_component(house, "tryout", {"tryout": {}})
    await until(lambda: heard)
    await house.async_block_till_done()
    refused = (await house.data["psm_reloader"]["manager"].async_about())["tryout"]["refused"]
    by = {one["what"]: one["allowed_by"] for one in refused}
    for name, what in (*heard[0]["said"].items(), *heard[0]["told"].items(), *by.items()):
        print(f"{name}: {what}")
    return SimpleNamespace(**heard[0], refused=by)


#: Of things that are not entities, and are somebody else's.
PRIVATE = ("hunter2", "Somebody at the door", "last_night", "1234", "The porch")


@pytest.mark.asyncio
async def test_nothing_is_said_of_what_is_not_there_for_it(told_house, tmp_path) -> None:
    found = await tried(told_house, tmp_path, {"shares": {"actions": ["other.fail"]}})
    pairs = found.said.pop("pairs")
    for name, what in {**found.said, **found.told}.items():
        if name.startswith("media-source://"):
            continue
        assert not [h for h in (*HIDDEN, *PRIVATE) if h in str(what)], (name, what)
    for (one, there), (other, not_there) in pairs:
        for a, b in (("light.hall", "light.no"), ("hall", "attic"), ("cellar", "roof")):
            there, not_there = there.replace(a, "X"), not_there.replace(b, "X")
        assert there == not_there, (one, other)
    assert found.said["dialogs"] == ["tryout"]
    assert "unknown is stuck, and so is unknown" in found.said["fails"]
    assert found.said["media-source://tryout/hello"] == "/api/tryout/hello"


def reaching(house, access: dict):  # noqa: F811
    from isolation.objects import Reach, Refusals, kinds

    return Reach("tryout", access, Refusals(), kinds=kinds(house), hass=house)


KITCHEN = {
    "ha": "list",
    "rules": [["allow", "area", "kitchen"], ["allow", "entity", "light.house"]],
}
PLACES = {"area_id": ["kitchen", "hall"]}


@pytest.mark.parametrize(
    ("action", "aim", "is_for"),
    [
        ("recorder.get_history", PLACES, ["light.kitchen"]),
        ("recorder.get_history", {"label_id": "nice"}, ["light.kitchen"]),
        ("recorder.get_history", {"entity_id": "all"}, ["light.house", "light.kitchen"]),
        ("recorder.get_history", {"device_id": "Lamp"}, ["light.kitchen"]),
        ("zha.permit", PLACES, ["light.kitchen"]),
        ("zha.permit", {"area_id": "attic"}, None),
        ("zha.permit", {"area_id": "hall"}, None),
        ("zha.permit", {"device_id": "Lamp"}, "as it was"),
        ("zha.permit", {"device_id": "Secret device"}, None),
        ("zha.permit", {"device_id": "Lamp", "area_id": "hall"}, ["light.kitchen"]),
        ("zha.permit", {"entity_id": ["light.kitchen", "light.no"]}, "as it was"),
    ],
)
async def test_an_action_is_for_those_that_are_its_to_use(
    told_house, action: str, aim: dict, is_for: list[str] | str | None
) -> None:
    """However it is aimed, and also if it finds out by itself whom it is for."""
    from homeassistant.helpers import entity_registry
    from isolation import doings

    if "device_id" in aim:
        one = {"Lamp": "light.kitchen", "Secret device": "lock.front"}[aim["device_id"]]
        aim = aim | {"device_id": entity_registry.async_get(told_house).async_get(one).device_id}

    given = dict(aim)
    reach = reaching(told_house, {"see": KITCHEN, "control": KITCHEN})
    if is_for is None:
        with pytest.raises(PermissionError) as refused:
            doings.do(reach, action, given, entities=False, its=False)
        assert not [h for h in HIDDEN if h in str(refused.value)]
        return
    assert doings.do(reach, action, given, entities=False, its=False)
    assert given == (aim if is_for == "as it was" else {"entity_id": is_for})


async def test_what_others_have_to_play_is_for_who_plays_it(told_house) -> None:
    from homeassistant.components import media_source

    async def ask(reach, function, ident):
        args = [told_house, ident] + [None] * (function is media_source.async_resolve_media)
        instead = reach.call(None, function, args, {})
        return await (instead[0] if instead is not None else function(*args))

    see = {"ha": "list", "rules": [["allow", "entity", "camera.porch"]]}
    nvr, porch = "media-source://nvr/last_night", "media-source://camera/camera.porch"
    reach = reaching(told_house, {"see": see})
    assert (await ask(reach, media_source.async_resolve_media, porch)).url.endswith("porch")
    shown = await ask(reach, media_source.async_browse_media, "media-source://camera")
    assert [c.identifier for c in shown.children] == ["camera.porch", "camera.shed"]
    for ident in (nvr, "media-source://media_source/party.mp4", "media-source://tts/x?message=hi"):
        with pytest.raises(PermissionError):
            await ask(reach, media_source.async_resolve_media, ident)
    with pytest.raises(PermissionError):
        await ask(reach, media_source.async_browse_media, "media-source://nvr")
    # Where there is nothing but the media folder, nothing in particular would be that.
    assert (await ask(reach, media_source.async_browse_media, None)).domain is None
    reach.playing += 1
    assert (await ask(reach, media_source.async_resolve_media, nvr)).url == "/api/nvr/last_night"
    reach = reaching(told_house, {"shares": {"integrations": ["nvr"]}})
    assert (await ask(reach, media_source.async_resolve_media, nvr)).url == "/api/nvr/last_night"
    with pytest.raises(Unresolvable):
        await ask(reach, media_source.async_resolve_media, porch)


async def test_it_is_playing_only_as_long_as_it_does() -> None:
    from isolation.host import _psm_ask

    seen, reach = [], SimpleNamespace(answering=0, playing=0)

    async def asked(_whom, name, _args, _more):
        seen.append((name, reach.answering, reach.playing))
        if name == "async_browse_media":
            raise BrowseError("x")

    it = SimpleNamespace(
        _psm_original=None,
        _psm_extension=SimpleNamespace(reach=reach, runtime=SimpleNamespace(async_method=asked)),
    )
    await _psm_ask(it, "async_play_media", (), {})
    with pytest.raises(BrowseError):
        await _psm_ask(it, "async_browse_media", (), {})
    await _psm_ask(it, "async_turn_on", (), {})
    assert seen == [
        ("async_play_media", 0, 1),
        ("async_browse_media", 0, 1),
        ("async_turn_on", 0, 0),
    ]
    assert reach.playing == 0


async def test_it_speaks_for_itself_only(hass) -> None:  # noqa: F811
    """In the activity log, and where Home Assistant says what somebody has to see to."""
    from homeassistant.components import logbook
    from homeassistant.helpers import issue_registry

    reach, described = reaching(hass, {"shares": {"hears": ["doorbell"]}}), {}
    hass.data[logbook.DOMAIN] = SimpleNamespace(external_events=described)

    def describe(_hass, function) -> None:
        for event in ("tryout_pressed", "doorbell", "automation_triggered", "call_service"):
            args = ["automation", event, lambda _event: {}]
            try:
                reach.call(None, function, args, {})
            except PermissionError:
                continue
            function(*args)

    logbook._process_logbook_platform(
        hass, "tryout", SimpleNamespace(async_describe_events=describe)
    )
    assert {k: v[0] for k, v in described.items()} == {
        "tryout_pressed": "tryout", "doorbell": "tryout",
    }  # fmt: skip
    how = {"is_fixable": False, "severity": "error", "translation_key": "x"}
    for function, more in (
        (issue_registry.async_create_issue, how), (issue_registry.async_delete_issue, {}),
    ):  # fmt: skip
        assert reach.call(None, function, [hass, "tryout", "x"], dict(more)) is None
        with pytest.raises(PermissionError):
            reach.call(None, function, [hass, "psm_reloader", "x"], dict(more))


@pytest.mark.parametrize(
    ("access", "name"),
    [
        ({}, None),
        ({"see": {"ha": "all"}}, None),
        ({"see": {"ha": "list", "rules": [["allow", "type", "person"]]}}, "Alex"),
        ({"see": {"ha": "list", "rules": [["allow", "entity", "person.alex"]]}}, "Alex"),
        ({"permissions": ["accounts"]}, "Alex"),
    ],
)
async def test_a_user_has_the_name_of_somebody_that_it_sees(house, access, name) -> None:  # noqa: F811
    from homeassistant.auth.models import User

    alex, other = (User(name=n, perm_lookup=None) for n in ("Alex", "Somebody"))
    house.states.async_set("person.alex", "home", {"user_id": alex.id})
    reach = reaching(house, access)
    assert reach.shown(alex, "name", alex.name) == name
    assert reach.shown(other, "name", other.name) == (
        "Somebody" if "permissions" in access else None
    )
    assert reach.shown(alex, "id", alex.id) == alex.id


@pytest.mark.parametrize("asks", [False, True])
async def test_only_who_asks_for_a_name_has_asked_for_it(house, guest, asks: bool) -> None:  # noqa: F811
    from homeassistant.auth.models import User

    alex = User(name="Alex", perm_lookup=None, is_active=True)
    house.states.async_set("person.alex", "home", {"user_id": alex.id})
    reach = reaching(house, {})
    call = guest(policy=reach)
    assert await call("about_a_user", alex, asks) == [alex.id, True, None]
    assert [r["what"] for r in reach.refusals.all()] == (["the name of a user"] if asks else [])

    alex.is_active = False
    assert (await call("about_a_user", alex, asks))[1] is False, "as it is now"


@pytest.fixture
def commands():
    """Home Assistant's record of voice commands, with one in it."""
    from homeassistant.components.assist_pipeline import models, runtime

    record = object.__new__(runtime.PipelineData)
    debug = runtime.PipelineRunDebug()
    for kind, data in (
        ("run-start", {"conversation_id": "one", "satellite_id": "assist_satellite.kitchen"}),
        ("intent-end", {"intent_output": {"speech": {"plain": "The cake is in the attic"}}}),
        ("run-end", None),
    ):
        debug.events.append(models.PipelineEvent(models.PipelineEventType(kind), data))
    record.pipeline_debug = {"kitchen": {"first": debug}}
    return record


ASSISTANT = {"permissions": ["assistant"], "see": {"ha": "all"}}


async def test_who_may_use_the_assistant_reads_what_was_said_to_it(house, guest, commands) -> None:  # noqa: F811
    debug = commands.pipeline_debug["kitchen"]["first"]
    reach = reaching(house, ASSISTANT)
    [(run, timestamp, events)] = await guest(policy=reach)("last_commands", commands)
    assert (run, timestamp) == ("first", debug.timestamp)
    assert events == [(str(e.type), e.data, e.timestamp) for e in debug.events]
    assert [e[0] for e in events] == ["run-start", "intent-end", "run-end"]
    assert not reach.refusals.all()


@pytest.mark.parametrize("what", ["events", "timestamp"])
async def test_nobody_else_is_told_what_was_said(house, guest, commands, what) -> None:  # noqa: F811
    reach = reaching(house, {"see": {"ha": "all"}})
    with pytest.raises(PermissionError):
        await guest(policy=reach)("asks_what_was_said", commands, what)
    [refused] = reach.refusals.all()
    assert refused["what"] == f"PipelineRunDebug.{what}"
    assert refused["allowed_by"] == {"permission": "assistant"}
    [event, *_] = commands.pipeline_debug["kitchen"]["first"].events
    for name in ("type", "data", "timestamp"):
        with pytest.raises(PermissionError):
            reach.attribute(event, name)
    with pytest.raises(PermissionError):
        reach.special(event, "__repr__")


async def test_the_record_of_voice_commands_is_only_to_be_read(house, guest, commands) -> None:  # noqa: F811
    before = copy.deepcopy(commands.pipeline_debug)
    refused = await guest(policy=reaching(house, ASSISTANT))("rewrites_what_was_said", commands)
    assert {"the list", "when", "an event"} <= set(refused)
    assert commands.pipeline_debug == before
