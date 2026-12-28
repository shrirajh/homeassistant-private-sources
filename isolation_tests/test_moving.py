"""An integration moves into a process of its own, and back, and Home Assistant goes on running."""

from __future__ import annotations

import asyncio
import json
import logging
import os
import sys
from types import SimpleNamespace

import pytest

pytest.importorskip("homeassistant")

import aiohttp
from aiohttp import web
from homeassistant.components.websocket_api.connection import ActiveConnection
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component
from test_manager import AddOn, about, add_entry, add_on, hass, helper  # noqa: F401

from conftest import until

pytestmark = pytest.mark.asyncio

#: It cleans up nothing at all when it is unloaded, and does not take it well to be there twice.
UNTIDY = """
import asyncio, os
from datetime import timedelta
from pathlib import Path
import attr
import voluptuous as vol
from aiohttp import web
from homeassistant.components import websocket_api
from homeassistant.core import SupportsResponse, callback
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.event import async_track_state_change_event, async_track_time_interval
from homeassistant.helpers.http import HomeAssistantView

ME = {{"version": "{version}", "pid": os.getpid()}}

@attr.s(auto_attribs=True)
class Thing:
    size: int = 1  # some functions of all classes like this one now say that they are from here

class Where(HomeAssistantView):
    url, name, requires_auth = "/api/tryout/where", "api:tryout:where", False

    async def get(self, request):
        return web.json_response(ME)

@websocket_api.websocket_command({{vol.Required("type"): "tryout/where"}})
@callback
def ws_where(hass, connection, msg):
    connection.send_result(msg["id"], ME)

async def async_setup(hass, config):
    assert "tryout_flag" not in hass.data, "it is here already"
    hass.data["tryout_flag"] = True

    async def about(call):
        return {{**ME, "yaml": dict(config.get("tryout") or {{}})}}

    @callback
    def say(how):
        hass.bus.async_fire("tryout_said", {{**ME, "how": how}})

    async def go_on():
        while True:
            await asyncio.sleep(0.02)
            say("task")

    hass.http.register_view(Where())
    websocket_api.async_register_command(hass, ws_where)
    hass.services.async_register("tryout", "about", about, supports_response=SupportsResponse.ONLY)
    hass.bus.async_listen("tryout_asked", callback(lambda event: say("event")))
    async_dispatcher_connect(hass, "tryout_signal", callback(lambda: say("signal")))
    async_track_state_change_event(hass, ["light.garage"], callback(lambda event: say("state")))
    async_track_time_interval(hass, callback(lambda now: say("time")), timedelta(seconds=0.02))
    hass.async_create_background_task(go_on(), "tryout goes on")
    return True

async def async_setup_entry(hass, entry):
    entry.add_update_listener(updated)
    await hass.config_entries.async_forward_entry_setups(entry, ["sensor"])
    return True

async def updated(hass, entry):
    hass.bus.async_fire("tryout_said", {{**ME, "how": "entry"}})

async def async_unload_entry(hass, entry):
    return await hass.config_entries.async_unload_platforms(entry, ["sensor"])
"""


DIAGNOSTICS = """
import os

async def async_get_config_entry_diagnostics(hass, entry):
    return {{"version": "{version}", "pid": os.getpid()}}
"""


@pytest.fixture
async def site(hass: HomeAssistant):  # noqa: F811
    """What Home Assistant answers over the web."""
    app = web.Application()
    app._router.freeze = lambda: None  # views come later, as they do in Home Assistant
    hass.http = SimpleNamespace(
        app=app,
        server_port=None,
        register_view=lambda view: made(view).register(hass, app, app.router),
    )
    runner = web.AppRunner(app)
    await runner.setup()
    where = web.TCPSite(runner, "127.0.0.1", 0)
    await where.start()
    async with aiohttp.ClientSession(f"http://127.0.0.1:{runner.addresses[0][1]}") as session:
        yield session
    await runner.cleanup()
    hass.http = None


def made(view):
    return view() if isinstance(view, type) else view


async def everything(hass: HomeAssistant, site: aiohttp.ClientSession, entry) -> dict:  # noqa: F811
    """What it says in all the ways that it can, and how many of it do."""
    said: dict[str, list] = {}
    stop = hass.bus.async_listen(
        "tryout_said",
        lambda e: said.setdefault(e.data["how"], []).append((e.data["version"], e.data["pid"])),
    )
    from homeassistant.helpers.dispatcher import async_dispatcher_send

    hass.bus.async_fire("tryout_asked")
    async_dispatcher_send(hass, "tryout_signal")
    hass.states.async_set("light.garage", "on", {"seen": os.urandom(4).hex()})
    if entry is not None:
        hass.config_entries.async_update_entry(entry, options={"seen": os.urandom(4).hex()})
    ways = {"event", "signal", "state", "time", "task"} | ({"entry"} if entry else set())
    await until(lambda: set(said) == ways and len(said["time"]) > 3 and len(said["task"]) > 3)
    stop()
    once = {how: said[how] for how in ways - {"time", "task"}}
    assert all(len(found) == 1 for found in once.values()), f"by one of it, and not two: {once}"

    async with site.get("/api/tryout/where") as answer:
        said["web"] = [tuple((await answer.json()).values())]
    answers = []
    user = SimpleNamespace(id="somebody", is_admin=True)
    page = ActiveConnection(logging.getLogger("page"), hass, answers.append, user, None, None)
    handler, _schema = hass.data["websocket_api"]["tryout/where"]
    handler(hass, page, {"id": 1, "type": "tryout/where"})
    await until(lambda: answers)
    [answer] = answers
    found = (answer if isinstance(answer, dict) else json.loads(answer))["result"]
    said["command"] = [(found["version"], found["pid"])]
    if entry is not None:
        [asked] = hass.data["diagnostics"].platforms.values()
        found = await asked.config_entry_diagnostics(hass, entry)
        said["diagnostics"] = [(found["version"], found["pid"])]
    found = await about(hass)
    said["action"] = [(found["version"], found["pid"])]
    [who] = {who for found in said.values() for who in found}
    return {"version": who[0], "inside": who[1] == os.getpid()}


@pytest.mark.parametrize("isolated", [True, False])
async def test_it_moves_there_and_back(hass, add_on, site, isolated: bool) -> None:  # noqa: F811
    add_on.code, add_on.more = UNTIDY, {"diagnostics.py": DIAGNOSTICS}
    add_on.install("1.0.0", isolated=isolated)
    assert await async_setup_component(hass, "psm_reloader", {})
    assert await async_setup_component(hass, "diagnostics", {})
    entry = await add_entry(hass)
    assert await everything(hass, site, entry) == {"version": "1.0.0", "inside": not isolated}
    for version in ("2.0.0", "3.0.0", "4.0.0"):
        isolated = not isolated
        add_on.install(version, isolated=isolated)
        done = await helper().async_reload_integration(hass, "tryout")
        assert done == {"domain": "tryout", "version": version, "entries": 1, "stays": [],
                        "isolated": isolated}  # fmt: skip
        assert entry.state is ConfigEntryState.LOADED
        assert await everything(hass, site, entry) == {"version": version, "inside": not isolated}
        assert hass.states.get("sensor.tryout_version").state == version
        there = [r.canonical for r in hass.http.app.router.resources()]
        assert [url for url in there if "tryout" in url] == ["/api/tryout/where"]
        extensions = hass.data["psm_reloader"]["manager"].extensions
        assert list(extensions) == (["tryout"] if isolated else [])


@pytest.mark.parametrize("isolated", [True, False])
async def test_one_from_configuration_yaml_moves_as_well(
    hass, add_on, site, isolated: bool  # noqa: F811
) -> None:  # fmt: skip
    config = {"tryout": {"colour": "red"}}
    hass.config_entries._hass_config = config
    add_on.code = UNTIDY
    add_on.install("1.0.0", isolated=isolated)
    assert await async_setup_component(hass, "psm_reloader", {})
    assert await async_setup_component(hass, "tryout", config)
    add_on.install("2.0.0", isolated=not isolated)
    await helper().async_reload_integration(hass, "tryout")
    assert await everything(hass, site, None) == {"version": "2.0.0", "inside": isolated}
    assert (await about(hass))["yaml"] == {"colour": "red"}


@pytest.mark.parametrize(
    ("instead", "why"),
    [
        ("async def async_unload_entry(hass, entry):\n    return False", "refused to unload"),
        ("", "it cannot be unloaded"),
    ],
)
async def test_one_that_cannot_be_unloaded_goes_on_where_it_is(
    hass, add_on, site, instead: str, why: str  # noqa: F811
) -> None:  # fmt: skip
    add_on.code = UNTIDY.partition("async def async_unload_entry")[0] + instead
    add_on.install("1.0.0", isolated=False)
    assert await async_setup_component(hass, "psm_reloader", {})
    await add_entry(hass)
    add_on.install("2.0.0")
    with pytest.raises(helper().ReloadError, match=f"moves with the next restart: .*{why}"):
        await helper().async_reload_integration(hass, "tryout")
    assert await everything(hass, site, None) == {"version": "1.0.0", "inside": True}


async def test_a_new_version_brings_what_the_last_one_did_not_have(
    hass, add_on, site  # noqa: F811
) -> None:  # fmt: skip
    """Others look for it once, when an integration is loaded for the first time."""
    assert await async_setup_component(hass, "psm_reloader", {})
    assert await async_setup_component(hass, "diagnostics", {})
    add_on.install("1.0.0")
    entry = await add_entry(hass)
    assert not hass.data["diagnostics"].platforms
    for version in ("2.0.0", "3.0.0"):
        add_on.more = {"diagnostics.py": DIAGNOSTICS}
        add_on.install(version)
        await helper().async_reload_integration(hass, "tryout")
        await hass.async_block_till_done()
        [asked] = hass.data["diagnostics"].platforms.values()
        assert (await asked.config_entry_diagnostics(hass, entry))["version"] == version


async def test_what_stays_is_said(hass, add_on, site) -> None:  # noqa: F811
    """It has put something in the place of what is Home Assistant's, and keeps a thread."""
    from homeassistant.util import dt, location

    kept = dt.utcnow, location.distance, location.LocationInfo.__repr__
    add_on.code = UNTIDY.replace(
        "async def async_setup(hass, config):\n",
        """
import threading
from homeassistant.util import location
over = threading.Event()

def distance(*args):
    return 1

async def async_setup(hass, config):
    location.distance = distance
    location.LocationInfo.__repr__ = lambda self: "somewhere"
    threading.Thread(target=over.wait, args=(20,), name="tryout counts").start()
    threading.Thread(target=lambda: over.wait(20), name="tryout waits").start()
""",
    )
    try:
        add_on.install("1.0.0", isolated=False)
        assert await async_setup_component(hass, "psm_reloader", {})
        await add_entry(hass)
        over = sys.modules["custom_components.tryout"].over
        add_on.code = UNTIDY
        add_on.install("2.0.0")
        done = await helper().async_reload_integration(hass, "tryout")
        assert done["isolated"]
        assert done["stays"] == [
            "a thread (tryout waits)", "homeassistant.util.location.LocationInfo.__repr__",
            "homeassistant.util.location.distance",
        ]  # fmt: skip
    finally:
        over.set()
        dt.utcnow, location.distance, location.LocationInfo.__repr__ = kept


async def test_others_keep_theirs(hass, add_on, site) -> None:  # noqa: F811
    """Also one whose name begins in the same way."""
    add_on.code = UNTIDY
    add_on.install("1.0.0", isolated=False)
    assert await async_setup_component(hass, "psm_reloader", {})
    await add_entry(hass)
    hass.config.components.add("tryout_two")
    hass.data["tryout_two"] = hass.data["tryout_two_more"] = {"of": "another"}

    class States:
        """As a template sees them. It has its own opinion of names that it does not know."""

        __module__ = "homeassistant.helpers.template"

        def __getattr__(self, name):
            raise RuntimeError(f"Invalid domain name {name}")

    hass.data["template.states"] = states = {"all": States()}
    heard = []
    hass.bus.async_listen("tryout_asked", heard.append)
    asyncio.get_running_loop().call_later(0.01, heard.append, "time")
    add_on.install("2.0.0")
    assert (await helper().async_reload_integration(hass, "tryout"))["stays"] == []
    assert hass.data["tryout_two"] and hass.data["tryout_two_more"]
    assert hass.data["template.states"] is states and list(states) == ["all"]
    hass.bus.async_fire("tryout_asked")
    await until(lambda: len(heard) == 2)


async def test_the_others_have_their_turn(hass, add_on, site, monkeypatch) -> None:  # noqa: F811
    """There is a lot to go through, and what comes and goes meanwhile is none of its business."""

    class Kept:
        """As the many things that Home Assistant's own integrations keep."""

        __module__ = "homeassistant.components.shelf"

        def __init__(self, number: int) -> None:
            self.about, self.listeners = {"number": number, "more": {"a": 1}}, [number]

    add_on.code = UNTIDY
    add_on.install("1.0.0", isolated=False)
    assert await async_setup_component(hass, "psm_reloader", {})
    entry = await add_entry(hass)
    shelf = hass.data["shelf"] = {n: Kept(n) for n in range(500)}
    heard = hass.data["shelf_listeners"] = [lambda: None for _ in range(500)]
    addresses = hass.http.app.router
    for n in range(500):
        addresses.add_get(f"/shelf/{n}", lambda request: None)
    moving = sys.modules["custom_components.psm_reloader.isolation.moving"]
    monkeypatch.setattr(moving, "_A_TURN", 0)
    turns, going_on = 0, True

    def meanwhile() -> None:
        nonlocal turns
        turns += 1
        heard.append(lambda n=turns: n)
        shelf[f"new {turns}"] = Kept(turns)
        shelf.pop(500 - turns, None)
        if going_on:
            hass.loop.call_soon(meanwhile)

    meanwhile()
    add_on.install("2.0.0")
    done = await helper().async_reload_integration(hass, "tryout")
    going_on = False
    assert done["isolated"] and entry.state is ConfigEntryState.LOADED
    assert turns > 1500, "one after each thing that it looks at"
    assert len(heard) == 500 + turns and f"new {turns}" in shelf
    assert sum(r.canonical.startswith("/shelf/") for r in addresses.resources()) == 500
    assert await everything(hass, site, None) == {"version": "2.0.0", "inside": False}
