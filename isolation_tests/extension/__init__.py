"""An ordinary integration. Nothing in it knows that it does not run in Home Assistant."""

from __future__ import annotations

import json
import os

import voluptuous as vol
from aiohttp import web
from homeassistant.components import websocket_api
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, ServiceCall, SupportsResponse, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.dispatcher import async_dispatcher_connect, async_dispatcher_send
from homeassistant.helpers.event import async_track_state_change_event
from homeassistant.helpers.json import json_bytes, json_dumps
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from homeassistant.util.ssl import client_context
from homeassistant.util.yaml import dump

DOMAIN = "shaker"
PLATFORMS = [Platform.SENSOR, Platform.SWITCH]


def spin():
    while True:
        json.dumps(list(range(500)))


async def async_setup(hass: HomeAssistant, config) -> bool:
    hass.data.setdefault(DOMAIN, {})["pid"] = os.getpid()

    async def describe(call: ServiceCall):
        if call.data.get("fail"):
            raise HomeAssistantError("as asked")
        state = hass.states.get(call.data["entity"])
        return {
            "pid": os.getpid(),
            "state": state.state,
            "from": type(state).__name__,
            "user": call.context.user_id,
            "same hass": call.hass is hass,
            **(
                {"mqtt connected": c}
                if (c := hass.data[DOMAIN].get("connected")) is not None
                else {}
            ),
        }

    hass.services.async_register(
        DOMAIN,
        "describe",
        describe,
        vol.Schema({vol.Required("entity"): cv.entity_id, vol.Optional("fail"): cv.boolean}),
        supports_response=SupportsResponse.OPTIONAL,
    )

    @callback
    def freeze(_call: ServiceCall) -> None:
        assert os.path.isdir(os.environ["PSM_TEST_ROOM"])
        hass.loop.call_soon(spin)

    hass.services.async_register(DOMAIN, "freeze", freeze)

    async def shout(call: ServiceCall):
        """To whoever listens: something of our own, and somebody in the main process."""
        heard = []
        stop = async_dispatcher_connect(
            hass, "shaker_says", callback(lambda word: heard.append(word))
        )
        async_dispatcher_send(hass, "shaker_says", call.data["word"])
        at_once = list(heard)
        stop()
        async_dispatcher_send(hass, "shaker_says", "not for me")
        return {"at once": at_once, "after all": heard}

    hass.services.async_register(DOMAIN, "shout", shout, supports_response=SupportsResponse.ONLY)

    async def read_many(call: ServiceCall):
        """Enough of them to be worth a copy, and then things that have only just happened."""
        for _ in range(100):
            assert hass.states.get("light.lamp").state == call.data["now"]
        hass.states.async_set("shaker.own", "1", {"a": [1]})
        own = hass.states.get("shaker.own")
        hass.states.async_set("shaker.own", "2")
        after = hass.states.get("shaker.own").state
        hass.states.async_remove("shaker.own")
        return {
            "own": [own.state, own.attributes["a"], after, hass.states.get("shaker.own")],
            "is": [hass.states.is_state("light.lamp", call.data["now"]),
                   hass.states.is_state("light.none", "on")],
            "all": len(hass.states.async_all()), "sensors": len(hass.states.async_all("sensor")),
            "ids": sorted(hass.states.async_entity_ids("light")),
            "same": hass.states.get("LIGHT.lamp") is hass.states.get("light.lamp"),
            "reported": hass.states.get("light.lamp").last_reported.isoformat(),
        }  # fmt: skip

    hass.services.async_register(
        DOMAIN, "read_many", read_many, supports_response=SupportsResponse.ONLY
    )

    async def about_entry(_call: ServiceCall):
        """What is known of an entry is right at once after it has been changed, by anybody."""
        [entry] = hass.config_entries.async_entries(DOMAIN)
        before = dict(entry.data), entry.title
        hass.config_entries.async_update_entry(entry, data={"start": 10, "new": True}, title="B")
        return {"before": before, "after": (dict(entry.data), entry.title), "id": entry.entry_id}

    hass.services.async_register(
        DOMAIN, "about_entry", about_entry, supports_response=SupportsResponse.ONLY
    )

    async def burgle(call: ServiceCall):
        from . import burgle as burglar

        about = (hass.config.config_dir, call.data["secret_of"])
        return await hass.async_add_executor_job(burglar.attempts, *about)

    hass.services.async_register(DOMAIN, "burgle", burgle, supports_response=SupportsResponse.ONLY)

    async def ordinary(_call: ServiceCall):
        from . import burgle as burglar

        own = os.path.dirname(__file__)
        return await hass.async_add_executor_job(burglar.ordinary, hass.config.config_dir, own)

    hass.services.async_register(
        DOMAIN, "ordinary", ordinary, supports_response=SupportsResponse.ONLY
    )

    async def write_down(_call: ServiceCall):
        """What another integration has answered, and still has, for a file or for the web."""
        found = await hass.services.async_call(
            "library", "book", {}, blocking=True, return_response=True
        )
        return {
            "json": json.dumps(found), "home assistant": json_dumps(found), "yaml": dump(found),
            "web": web.json_response(found).text, "kept": {**found},
            "saved": json_bytes({"found": [found]}).decode(),
        }  # fmt: skip

    hass.services.async_register(
        DOMAIN, "write_down", write_down, supports_response=SupportsResponse.ONLY
    )

    async def keep(call: ServiceCall):
        """With Home Assistant's helper, as nearly all do."""
        store = Store(hass, 1, call.data["key"])
        found = await store.async_load()
        await store.async_save({"times": (found or {"times": 0})["times"] + 1})
        if call.data.get("remove"):
            await store.async_remove()
        return {"before": found, "after": await store.async_load()}

    hass.services.async_register(DOMAIN, "keep", keep, supports_response=SupportsResponse.ONLY)

    async def certificates(_call: ServiceCall):
        """The certificates that the running Home Assistant trusts."""
        return {"subjects": [str(c["subject"]) for c in client_context().get_ca_certs()]}

    hass.services.async_register(
        DOMAIN, "certificates", certificates, supports_response=SupportsResponse.ONLY
    )

    @websocket_api.websocket_command({vol.Required("type"): "shaker/echo", vol.Required("n"): int})
    @websocket_api.async_response
    async def echo(hass, connection, msg):
        connection.send_result(msg["id"], {"n": msg["n"] + 1, "admin": connection.user.is_admin})

    websocket_api.async_register_command(hass, echo)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    async def poll():
        return {"count": entry.data["start"] + len(seen)}

    seen: list[str] = []
    coordinator = DataUpdateCoordinator(
        hass, __import__("logging").getLogger(__name__), name=DOMAIN, update_method=poll
    )
    assert coordinator.config_entry is entry
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator

    @callback
    def followed(event) -> None:
        seen.append(event.data["new_state"].state)
        coordinator.async_set_updated_data({"count": entry.data["start"] + len(seen)})

    entry.async_on_unload(async_track_state_change_event(hass, ["light.lamp"], followed))
    entry.async_on_unload(
        async_dispatcher_connect(hass, "shaker_signal", callback(lambda word: seen.append(word)))
    )

    # Home Assistant's own MQTT connection, and callbacks of ours.
    if "mqtt" in hass.config.components:
        from homeassistant.components import mqtt
        from homeassistant.components.mqtt.models import ReceiveMessage
        from homeassistant.components.mqtt.subscription import (
            async_prepare_subscribe_topics,
            async_subscribe_topics,
            async_unsubscribe_topics,
        )

        @callback
        def received(message) -> None:
            assert isinstance(message, ReceiveMessage)
            seen.append(message.payload)
            coordinator.async_set_updated_data({"count": entry.data["start"] + len(seen)})
            hass.async_create_task(
                mqtt.async_publish(hass, "shaker/out", f"{message.topic}={message.payload}")
            )

        topics = async_prepare_subscribe_topics(
            hass, None, {"one": {"topic": "shaker/in", "msg_callback": received, "qos": 0}}
        )
        await async_subscribe_topics(hass, topics)
        entry.async_on_unload(lambda: async_unsubscribe_topics(hass, topics))
        hass.data[DOMAIN]["connected"] = hass.data["mqtt"].client.connected

    dr.async_get(hass).async_get_or_create(
        config_entry_id=entry.entry_id, identifiers={(DOMAIN, "one")}, name="The shaker"
    )
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
