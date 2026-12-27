"""What Home Assistant hands to an ordinary extension has to be of use to it: a picture can be
looked at, a condition can be asked, and what an entity has stored is there again. Each of these
is an object of Home Assistant's, and of a class that must be on the list."""

from __future__ import annotations

import asyncio
import json
import logging
import os
import signal
from pathlib import Path
from types import SimpleNamespace

import pytest

pytest.importorskip("homeassistant")

from homeassistant.core import Context, HomeAssistant
from homeassistant.helpers import (
    chat_session,
    group,
    icon,
    intent,
    issue_registry,
    restore_state,
    script,
)
from homeassistant.helpers.entity_component import EntityComponent
from homeassistant.helpers.template import Template
from homeassistant.loader import async_get_integration
from homeassistant.setup import async_setup_component
from test_manager import AddOn, add_entry, hass, helper  # noqa: F401

from conftest import until

pytestmark = pytest.mark.asyncio

SENSOR = '''
import datetime as dt
from homeassistant.components.number import RestoreNumber
from homeassistant.components.sensor import RestoreSensor, SensorEntity
from homeassistant.core import callback
from homeassistant.helpers.entity import Entity
from homeassistant.helpers.restore_state import ExtraStoredData, RestoreEntity


class Trips(ExtraStoredData):
    def __init__(self, trips, since):
        self.trips, self.since = trips, since

    def as_dict(self):
        return {"trips": self.trips, "since": self.since}


class Car(RestoreEntity, SensorEntity):
    """It stores what is its own, and not all that it stores is to be seen."""

    _attr_name = _attr_unique_id = "car"
    trips = [1]
    since = dt.datetime(2030, 1, 1, tzinfo=dt.UTC)

    @property
    def native_value(self):
        return len(self.trips)

    @property
    def extra_restore_state_data(self):
        return Trips(self.trips, self.since)

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        last, extra = await self.async_get_last_state(), await self.async_get_last_extra_data()
        if extra is not None:
            stored = extra.as_dict()
            self.trips = [*stored["trips"], int(last.state)]
            assert stored["since"].startswith("2030-01-01")
        self.async_on_remove(self.hass.bus.async_listen("tryout_drive", self.drive))

    @callback  # so that this is over before anything that comes later
    def drive(self, event):
        self.trips.append("on the quiet")  # and tells nobody


class Shared(Entity):
    """What many extensions have for all of their entities, and name after Home Assistant's."""

    @property
    def available(self):
        return self.name != "away"

    @property
    def extra_state_attributes(self):
        return {"from": "shared"}


class Away(SensorEntity, Shared):
    _attr_name = _attr_unique_id = "away"


class Here(SensorEntity, Shared):
    # As it was written before there were other ways, and still is.
    name = unique_id = "here"
    icon, should_poll = "mdi:car", False
    _attr_native_value = 5


class Meter(RestoreSensor):
    _attr_name = _attr_unique_id = "meter"
    _attr_native_unit_of_measurement = "kWh"

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        last = await self.async_get_last_sensor_data()
        self._attr_native_value = last.native_value + 1 if last is not None else 1


class Level(RestoreNumber):
    _attr_name = _attr_unique_id = "level"
    _attr_native_value = None

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        last = await self.async_get_last_number_data()
        self._attr_native_value = last.native_value if last is not None else 42


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([Car(), Meter(), Away(), Here()] if __name__.endswith("sensor") else [Level()])
'''

SETUP = """
async def async_setup_entry(hass, entry):
    await hass.config_entries.async_forward_entry_setups(entry, ["sensor", "number"])
    return True

async def async_unload_entry(hass, entry):
    return await hass.config_entries.async_unload_platforms(entry, ["sensor", "number"])
"""

SPEECH = """
from homeassistant.components import stt, tts

class Mouth(tts.TextToSpeechEntity):
    _attr_name = _attr_unique_id = "mouth"
    _attr_default_language, _attr_supported_languages = "en", ["en"]

    async def async_stream_tts_audio(self, request):
        async def sounds():
            async for word in request.message_gen:
                yield f"{request.language}:{word};".encode()
        return tts.TTSAudioResponse("wav", sounds())

class Ear(stt.SpeechToTextEntity):
    _attr_name = _attr_unique_id = "ear"
    supported_languages = ["en"]
    supported_formats, supported_codecs = [stt.AudioFormats.WAV], [stt.AudioCodecs.PCM]
    supported_bit_rates = [stt.AudioBitRates.BITRATE_16]
    supported_sample_rates = [stt.AudioSampleRates.SAMPLERATE_16000]
    supported_channels = [stt.AudioChannels.CHANNEL_MONO]

    async def async_process_audio_stream(self, metadata, stream):
        heard = b"".join([part async for part in stream]).decode()
        return stt.SpeechResult(f"{metadata.language} {int(metadata.sample_rate)}: {heard}",
                                stt.SpeechResultState.SUCCESS)

async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([Mouth() if __name__.endswith("tts") else Ear()])
"""

USES = """
import asyncio, re
import voluptuous as vol

async def async_setup(hass, config):
    from homeassistant.core import Context
    from homeassistant.helpers import condition, config_validation as cv, event, issue_registry
    from homeassistant.helpers.template import Template

    async def picture():
        from homeassistant.components import camera
        found = await camera.async_get_image(hass, "camera.door")
        return [found.content.decode(), found.content_type]

    async def conditions():
        about = cv.CONDITION_SCHEMA(
            {"condition": "state", "entity_id": "light.lamp", "state": "on"})
        about = await condition.async_validate_condition_config(hass, about)
        test = await condition.async_from_config(hass, about)
        found = [test(hass, {})]
        hass.states.async_set("light.lamp", "off")
        found.append(test(hass))
        if hasattr(test, "async_unload"):
            test.async_unload()
        return found

    async def a_template():
        heard = []
        def changed(what, updates):
            heard.append(updates[0].result)
        it = event.async_track_template_result(
            hass, [event.TrackTemplate(Template("{{ states('light.lamp') }}", hass), None)], changed)
        it.async_refresh()
        hass.states.async_set("light.lamp", "blue")
        while "blue" not in heard:
            await asyncio.sleep(0.01)
        it.async_remove()
        return "heard"

    async def templates():
        text = "{{ states('light.lamp') }} {{ is_state('light.lamp', 'blue') }} {{ now().year > 1 }}"
        found = Template(text, hass).async_render()
        text = "{{ states.light | map(attribute='entity_id') | list }} {{ x }}"
        strict = Template(text, hass).async_render({"x": 1}, strict=True)
        return [found, strict, cv.template("{{ 1 + 1 }}").async_render()]

    async def a_script():
        from homeassistant.helpers import script
        steps = cv.SCRIPT_SCHEMA([
            {"variables": {"a": "{{ states('light.lamp') }}"}},
            {"action": "notify.somebody", "data": {"message": "{{ a }} {{ given }}"}},
            {"condition": "template", "value_template": "{{ a == 'blue' }}"},
            {"event": "tryout_step", "event_data": {"b": "{{ a }}"}},
        ])
        steps = await script.async_validate_actions_config(hass, steps)
        it = script.Script(hass, steps, "Tryout", "tryout")
        done = asyncio.get_running_loop().create_future()
        stop = hass.bus.async_listen_once("tryout_step", lambda e: done.set_result(e.data["b"]))
        await it.async_run({"given": 5}, Context())
        return await done

    async def intents():
        from homeassistant.helpers import intent
        class Ask(intent.IntentHandler):
            intent_type = "TryoutAsk"
            slot_schema = {vol.Required("what"): cv.string}
            async def async_handle(self, about):
                answer = about.create_response()
                answer.async_set_speech(f"{self.async_validate_slots(about.slots)['what']['value']}!")
                return answer
        intent.async_register(hass, Ask())
        answer = await intent.async_handle(hass, "tryout", "TryoutAsk", {"what": {"value": "hi"}})
        return answer.speech["plain"]["speech"]

    async def of_all_kinds():
        from datetime import timedelta
        from homeassistant.helpers import (area_registry, chat_session, group, icon,
            instance_id, start, sun, translation)
        from homeassistant.helpers.debounce import Debouncer
        from homeassistant.helpers.storage import Store
        found = [len(await instance_id.async_get(hass)) > 8]
        area = area_registry.async_get(hass).async_get_or_create("Tryout room")
        found.append(area_registry.async_get(hass).async_get_area(area.id).name)
        heard = []
        start.async_at_started(hass, lambda _hass: heard.append("started"))
        event.async_call_later(hass, 0.01, lambda _now: heard.append("later"))
        event.async_track_time_interval(hass, lambda _now: heard.append("often"), timedelta(days=1))
        event.async_track_state_change_event(hass, "light.lamp", lambda e: heard.append("state"))
        hass.states.async_set("light.lamp", "green")
        while len(heard) < 3:
            await asyncio.sleep(0.01)
        found.append(sorted(heard))
        store = Store(hass, 1, "tryout.kept")
        await store.async_save({"a": 1})
        found.append(await Store(hass, 1, "tryout.kept").async_load())
        found.append(type(await translation.async_get_translations(hass, "en", "state")).__name__)
        found.append(sun.get_astral_event_next(hass, "sunset") is not None)
        found.append(group.expand_entity_ids(hass, ["light.lamp"]))
        found.append(type(await icon.async_get_icons(hass, "entity")).__name__)
        with chat_session.async_get_chat_session(hass, "one", context=Context()) as session:
            found.append(session.conversation_id)
        hass.states.async_set("light.lamp", "blue")
        return found

    async def some_states():
        heard = []
        it = event.async_track_state_change_filtered(
            hass, event.TrackStates(False, {"light.lamp"}, set()), lambda e: heard.append(e))
        it.async_update_listeners(event.TrackStates(False, {"light.other"}, set()))
        hass.states.async_set("light.lamp", "red")
        hass.states.async_set("light.other", "on")
        while not heard:
            await asyncio.sleep(0.01)
        it.async_remove()
        return [e.data["entity_id"] for e in heard]

    async def issues():
        def make(name):
            issue_registry.async_create_issue(hass, "tryout", name, is_fixable=False,
                severity=issue_registry.IssueSeverity.WARNING, translation_key="x")
        make("old"), make("still")
        if not hasattr(issue_registry, "async_refresh_issues"):
            issue_registry.async_delete_issue(hass, "tryout", "old")
            return "done"
        with issue_registry.async_refresh_issues(hass, "tryout"):
            make("still")
        return "done"

    async def its_own_states():
        hass.states.async_set("tryout.thing", "a", {"b": [1]})
        hass.states.async_set("sensor.nobody_has", 5)
        found = [hass.states.get("tryout.thing").state, hass.states.get("sensor.nobody_has").state]
        return [*found, hass.states.async_remove("tryout.thing")]

    async def actions():
        from collections import OrderedDict
        from homeassistant.util.read_only_dict import ReadOnlyDict
        async def heard(call):
            hass.states.async_set("tryout.call", str(dict(call.data)))
        call, state = hass.services.async_call, hass.states.get("light.lamp")
        for given in (ReadOnlyDict(message="a"), OrderedDict(message="b", data={"c": (1, {2})}),
                      {"message": state.state, "data": state.attributes}):
            await call("persistent_notification", "create", {"message": str(given)}, blocking=True)
            await call("notify", "somebody", given, blocking=True, target={"entity_id": ["a.b"]})
        return "called"

    tries = [v for v in list(locals().values()) if asyncio.iscoroutinefunction(v)]
    said = {}

    async def all_of_them():
        for one in tries:
            try:
                async with asyncio.timeout(10):
                    said[one.__name__] = await one()
            except BaseException as err:
                said[one.__name__] = f"{type(err).__name__}: {err}"[:300]
        hass.bus.async_fire("tryout_said", {"said": said})

    hass.async_create_background_task(all_of_them(), "tries")
    return True
"""


def install(config: Path, access: dict | None = None, **files: str) -> None:
    AddOn(config).install("1.0.0", access=access)
    for name, text in files.items():
        path = config / "psm_isolated/tryout/custom_components/tryout" / f"{name}.py"
        path.write_text(text)
        (config / f"custom_components/tryout/{name}.py").write_text(
            (config / "custom_components/tryout/sensor.py").read_text()
        )


def stored(hass: HomeAssistant, tmp_path: Path) -> dict[str, dict]:  # noqa: F811
    there = json.loads((tmp_path / ".storage/core.restore_state").read_text())["data"]
    return {one["state"]["entity_id"]: one["extra_data"] for one in there}


async def test_what_an_entity_has_stored_is_there_again(hass, tmp_path) -> None:  # noqa: F811
    install(tmp_path, sensor=SENSOR, number=SENSOR)
    (tmp_path / "psm_isolated/tryout/custom_components/tryout/__init__.py").write_text(SETUP)
    # Somebody else's, which is to be saved whatever becomes of the extension.
    assert await async_setup_component(hass, "input_text", {"input_text": {"note": {}}})
    entry = await add_entry(hass)

    def values() -> list[str]:
        return [hass.states.get(e).state for e in ("sensor.car", "sensor.meter", "number.level")]

    await until(lambda: values() == ["1", "1", "42"])
    assert hass.states.get("sensor.away").state == "unavailable"
    assert (here := hass.states.get("sensor.here")).state == "5"
    assert here.attributes["from"] == "shared" and here.attributes["icon"] == "mdi:car"
    assert not hass.data["entity_components"]["sensor"].get_entity("sensor.here").should_poll
    hass.bus.async_fire("tryout_drive")
    data = restore_state.async_get(hass)

    # Once in the same Home Assistant, and then in one that has only the file.
    assert await hass.config_entries.async_reload(entry.entry_id)
    await until(lambda: values() == ["3", "2", "42"])
    assert await hass.config_entries.async_unload(entry.entry_id)
    await data.async_dump_states()
    kept = stored(hass, tmp_path)
    assert kept["sensor.car"] == {
        "trips": [1, "on the quiet", 1],
        "since": "2030-01-01T00:00:00+00:00",
    }
    await data.async_load()
    assert type(data.async_get_stored_state("sensor.meter").extra_data).__name__ == (
        "RestoredExtraData"
    )
    assert await hass.config_entries.async_setup(entry.entry_id)
    await until(lambda: values() == ["4", "3", "42"])

    # And with its process gone, everybody's are still saved.
    (tmp_path / ".storage/core.restore_state").unlink()
    extension = hass.data["psm_reloader"]["manager"].extensions["tryout"]
    os.kill(extension.process.pid, signal.SIGSTOP)
    try:
        async with asyncio.timeout(5):
            await data.async_dump_states()
    finally:
        os.kill(extension.process.pid, signal.SIGCONT)
    kept = stored(hass, tmp_path)
    assert "input_text.note" in kept and len(kept["sensor.car"]["trips"]) == 4


async def test_speech_goes_in_and_out_as_it_comes(hass, tmp_path) -> None:  # noqa: F811
    from homeassistant.components import stt, tts

    install(tmp_path, tts=SPEECH, stt=SPEECH)
    for name in ("tts", "stt"):  # without the pages of theirs
        await async_get_integration(hass, name)
        hass.config.components.add(name)
        hass.data[name] = EntityComponent(logging.getLogger(__name__), name, hass)
    code = tmp_path / "psm_isolated/tryout/custom_components/tryout/__init__.py"
    code.write_text(SETUP.replace('"sensor", "number"', '"tts", "stt"'))
    entry = await add_entry(hass)
    assert entry.state.value == "loaded", entry.reason

    async def parts(*what):
        for one in what:
            await asyncio.sleep(0)
            yield one

    mouth, ear = hass.data["tts"].get_entity("tts.mouth"), hass.data["stt"].get_entity("stt.ear")
    answer = await mouth.async_stream_tts_audio(tts.TTSAudioRequest("en", {}, parts("a", "b")))
    assert answer.extension == "wav"
    assert [sound async for sound in answer.data_gen] == [b"en:a;", b"en:b;"]
    about = stt.SpeechMetadata(
        language="en", format=stt.AudioFormats.WAV, codec=stt.AudioCodecs.PCM,
        bit_rate=stt.AudioBitRates.BITRATE_16, channel=stt.AudioChannels.CHANNEL_MONO,
        sample_rate=stt.AudioSampleRates.SAMPLERATE_16000,
    )  # fmt: skip
    found = await ear.async_process_audio_stream(about, parts(b"hel", b"lo"))
    assert (found.text, found.result) == ("en 16000: hello", stt.SpeechResultState.SUCCESS)


async def test_what_is_handed_out_can_be_used(hass, tmp_path) -> None:  # noqa: F811
    from homeassistant.components import camera

    class Door(camera.Camera):
        _attr_name = "door"

        async def async_camera_image(self, width=None, height=None) -> bytes:
            return b"a picture"

    heard = []

    async def notified(call) -> None:
        heard.append(dict(call.data))

    notified.__module__ = "homeassistant.components.notify.legacy"
    notified.__qualname__ = "BaseNotificationService._async_notify_message_service"
    hass.services.async_register("notify", "somebody", notified)
    assert await async_setup_component(hass, "persistent_notification", {})
    # Without the pages that Home Assistant has for them, which would want a server.
    hass.config.components.add("camera")
    hass.data["camera"] = EntityComponent(logging.getLogger(__name__), "camera", hass)
    await hass.data["camera"].async_add_entities([Door()])
    hass.states.async_set("light.lamp", "on", {"x": {"y": [1]}})

    # It has done all of this itself before.
    for strict in (True, False):
        Template("{{ states.light | list }}", hass).async_render(strict=strict)
    await script.Script(hass, [], "Mine", "mine").async_run(context=Context())
    intent.async_register(hass, intent.ServiceIntentHandler("Mine", "light", "turn_on"))
    assert group.expand_entity_ids(hass, ["light.lamp"]) == ["light.lamp"]
    await icon.async_get_icons(hass, "entity")
    with chat_session.async_get_chat_session(hass, None, context=Context()):
        pass

    said: list[dict] = []
    hass.bus.async_listen("tryout_said", lambda e: said.append(e.data["said"]))
    install(tmp_path)
    (tmp_path / "psm_isolated/tryout/custom_components/tryout/__init__.py").write_text(USES)
    hass.data.pop("custom_components", None)
    assert await async_setup_component(hass, "tryout", {"tryout": {}})
    await until(lambda: said)
    assert said[0] == {
        "picture": ["a picture", "image/jpeg"], "conditions": [True, False], "a_template": "heard",
        "templates": ["blue True True", "['light.lamp'] 1", 2], "a_script": "blue", "intents": "hi!",
        "of_all_kinds": [True, "Tryout room", ["later", "started", "state"], {"a": 1}, "dict", True, ["light.lamp"], "dict", "one"],
        "some_states": ["light.other"], "issues": "done", "its_own_states": ["a", "5", True],
        "actions": "called",
    }  # fmt: skip
    assert {k[1] for k in issue_registry.async_get(hass).issues if k[0] == "tryout"} == {"still"}
    assert heard.pop(0) == {"message": "blue 5"}
    assert heard == [
        {"message": "a", "entity_id": ["a.b"]},
        {"message": "b", "data": {"c": (1, {2})}, "entity_id": ["a.b"]},
        {"message": "red", "data": {}, "entity_id": ["a.b"]},
    ]
    assert (await hass.data["psm_reloader"]["manager"].async_about())["tryout"]["refused"] == []


TOPICS = """
from homeassistant.components.mqtt.subscription import (
    async_prepare_subscribe_topics, async_unsubscribe_topics)
from homeassistant.core import SupportsResponse

async def async_setup(hass, config):
    async def follow(call):
        topics = {{"door": {{"topic": "door/state", "msg_callback": lambda message: None}}}}
        kept = async_prepare_subscribe_topics(hass, None, topics)
        return {{"kept": list(kept), "after": async_unsubscribe_topics(hass, kept)}}

    hass.services.async_register("tryout", "follow", follow, supports_response=SupportsResponse.ONLY)
    return True

async def async_setup_entry(hass, entry):
    return True
"""


async def test_what_is_a_function_with_some_of_it_given_is_home_assistants_as_well(
    hass,  # noqa: F811
    tmp_path,
) -> None:
    """As it has one to stop following topics of MQTT."""
    from homeassistant.components.mqtt import subscription  # noqa: F401 - it is in use

    hass.data["mqtt"] = SimpleNamespace(debug_info_entities={})
    hass.config.components.add("mqtt")
    add_on = AddOn(tmp_path)
    add_on.code = TOPICS
    add_on.install("1.0.0")
    await add_entry(hass)
    done = await hass.services.async_call(
        "tryout", "follow", {}, blocking=True, return_response=True
    )
    assert done == {"kept": ["door"], "after": {}}
