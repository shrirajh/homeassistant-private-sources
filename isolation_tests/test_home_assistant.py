"""A real Home Assistant core on one side, and an ordinary integration in a process on the other."""

from __future__ import annotations

import asyncio
import json
import logging
import os
import time
from pathlib import Path

import pytest

pytest.importorskip("homeassistant")

from homeassistant.auth.models import User
from homeassistant.components.websocket_api.connection import ActiveConnection
from homeassistant.config_entries import ConfigEntry, ConfigEntryState
from homeassistant.core import Context, HomeAssistant, SupportsResponse, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import device_registry, entity_registry
from homeassistant.helpers.dispatcher import async_dispatcher_connect, async_dispatcher_send
from isolation import host
from isolation.access import own_folder

from conftest import opened, until

pytestmark = pytest.mark.asyncio
CODE, DOMAIN = "extension", "shaker"
REMOTE = ("homeassistant.util.ssl",)


async def set_up(hass: HomeAssistant, extension) -> ConfigEntry:
    hass.states.async_set("light.lamp", "off")
    entry = ConfigEntry(
        version=1, minor_version=1, domain="shaker", title="Shaker", source="user", unique_id=None,
        data={"start": 10}, options={}, discovery_keys={}, subentries_data=None,
    )  # fmt: skip
    await hass.config_entries.async_add(entry)
    await hass.async_block_till_done()
    return entry


def own_number(extension) -> int:
    """What the process has for its number, which is 1 if it has a table of its own."""
    status = Path(f"/proc/{extension.process.pid}/status").read_text().splitlines()
    return int(next(x for x in status if x.startswith("NSpid:")).split()[-1])


def value(hass: HomeAssistant, name: str) -> str:
    return hass.states.get(name).state


async def test_an_ordinary_integration_runs_elsewhere_and_shows_here(hass, extension) -> None:
    entry = await set_up(hass, extension)
    assert entry.state is ConfigEntryState.LOADED, entry.reason
    count = next(s for s in hass.states.async_all("sensor") if s.name.endswith("Count"))
    assert count.state == "10" and count.name == "The shaker Count"
    assert count.attributes["pid"] == own_number(extension) != os.getpid()
    assert count.attributes["id"] == count.entity_id
    assert count.attributes["state_class"] == "measurement"
    assert value(hass, "sensor.warm") == "100.0", "converted here, by Home Assistant's own class"

    registry = entity_registry.async_get(hass)
    [device] = device_registry.async_entries_for_config_entry(
        device_registry.async_get(hass), entry.entry_id
    )
    assert registry.async_get(count.entity_id).device_id == device.id
    assert "shaker" not in hass.data, "what is the extension's own stays with it"


async def test_it_is_added_on_the_page_like_any_other(hass, extension) -> None:
    hass.states.async_set("light.lamp", "off")
    flows = hass.config_entries.flow
    form = await flows.async_init("shaker", context={"source": "user"})
    assert form["type"] == "form" and form["data_schema"]({"start": 1}) == {"start": 1}
    form = await flows.async_configure(form["flow_id"], {"start": -1})
    assert form["errors"] == {"start": "negative"}
    made = await flows.async_configure(form["flow_id"], {"start": 20})
    await hass.async_block_till_done()
    entry = made["result"]
    assert (entry.title, dict(entry.data), entry.unique_id) == (
        "Asked 3 times",
        {"start": 20},
        "the-one",
    )
    assert entry.state is ConfigEntryState.LOADED

    form = await flows.async_init("shaker", context={"source": "user"})
    assert (await flows.async_configure(form["flow_id"], {"start": 1}))[
        "reason"
    ] == "already_configured"

    assert entry.supports_options
    form = await hass.config_entries.options.async_init(entry.entry_id)
    done = await hass.config_entries.options.async_configure(form["flow_id"], {"fast": True})
    assert done["type"] == "create_entry" and entry.options == {"start": 20, "fast": True}


async def test_what_happens_here_reaches_it_and_comes_back(hass, extension) -> None:
    await set_up(hass, extension)
    count = next(s.entity_id for s in hass.states.async_all("sensor") if "count" in s.entity_id)
    hass.states.async_set("light.lamp", "on")
    await until(lambda: value(hass, count) == "11")
    async_dispatcher_send(hass, "shaker_signal", "hello")
    hass.states.async_set("light.lamp", "off")
    await until(lambda: value(hass, count) == "13")


async def test_actions_run_there(hass, extension) -> None:
    await set_up(hass, extension)
    for action, state in (("turn_on", "on"), ("turn_off", "off")):
        await hass.services.async_call(
            "switch", action, {"entity_id": "switch.pump"}, blocking=True
        )
        await until(lambda state=state: value(hass, "switch.pump") == state)

    answer = await hass.services.async_call(
        "shaker", "describe", {"entity": "light.lamp"}, blocking=True, return_response=True,
        context=Context(user_id="somebody"),
    )  # fmt: skip
    assert answer == {"pid": own_number(extension), "state": "off", "from": "State",
                      "user": "somebody", "same hass": True}  # fmt: skip
    with pytest.raises(HomeAssistantError, match="as asked"):
        await hass.services.async_call(
            "shaker", "describe", {"entity": "light.lamp", "fail": True}, blocking=True
        )
    import voluptuous as vol

    with pytest.raises(vol.Invalid):
        await hass.services.async_call("shaker", "describe", {"entity": "nonsense!"}, blocking=True)


async def test_signals_are_heard_on_both_sides_and_once(hass, extension) -> None:
    await set_up(hass, extension)
    heard = []

    def hear(word: str) -> None:
        heard.append(word)

    async_dispatcher_connect(hass, "shaker_says", callback(hear))
    # Whoever listens has to do with it, or it would be a way to give orders to Home Assistant.
    hear.__module__ = "custom_components.friend"
    await hass.services.async_call("shaker", "shout", {"word": "psst"}, return_response=True,
                                   blocking=True)  # fmt: skip
    assert heard == []
    assert extension.refusals.all()[0]["allowed_by"] == {"integration": "friend"}
    hear.__module__ = "custom_components.shaker"
    waited = dict(extension.link.waited)
    answer = await hass.services.async_call(
        "shaker", "shout", {"word": "hello"}, blocking=True, return_response=True
    )
    assert answer == {"at once": ["hello"], "after all": ["hello"]}
    assert heard == ["hello", "not for me"]
    assert extension.link.waited == waited, "and Home Assistant did not stand still for it"


async def test_whoever_reads_many_states_has_a_copy_that_is_never_behind(hass, extension) -> None:
    await set_up(hass, extension)

    async def read(now: str) -> dict:
        extension.link.asked.clear()
        return await hass.services.async_call(
            "shaker", "read_many", {"now": now}, blocking=True, return_response=True
        )

    found = await read("off")
    asked = sum(n for (_cls, name), n in extension.link.asked.items() if name == "get")
    assert asked == 30, "and then it had the copy"
    assert found["own"] == ["1", [1], "2", None] and found["is"] == [True, False]
    assert found["all"] == len(hass.states.async_all()) and found["same"] is True
    assert found["sensors"] == len(hass.states.async_all("sensor"))
    assert found["ids"] == ["light.lamp"]

    hass.states.async_set("light.lamp", "on")
    hass.states.async_set("light.lamp", "on")  # the same again, which is only reported
    found = await read("on")
    assert found["reported"] == hass.states.get("light.lamp").last_reported.isoformat()
    assert not [name for (_cls, name) in extension.link.asked if name == "get"]


async def test_an_entry_is_known_as_it_is_now(hass, extension) -> None:
    entry = await set_up(hass, extension)

    async def about() -> dict:
        return await hass.services.async_call(
            "shaker", "about_entry", {}, blocking=True, return_response=True
        )

    found = await about()
    assert found["id"] == entry.entry_id
    assert tuple(found["before"]) == ({"start": 10}, "Shaker")
    assert tuple(found["after"]) == ({"start": 10, "new": True}, "B")
    hass.config_entries.async_update_entry(entry, title="C")
    assert (await about())["before"][1] == "C"


async def test_it_looks_at_home_assistants_own_tls_context(hass, extension) -> None:
    """A certificate that only the running Home Assistant has loaded."""
    from homeassistant.util.ssl import client_context

    await set_up(hass, extension)
    client_context().load_verify_locations(cadata=made_up_authority("Only in here"))
    found = await hass.services.async_call(
        "shaker", "certificates", {}, blocking=True, return_response=True
    )
    assert len(found["subjects"]) > 50 and "Only in here" in found["subjects"][-1]


async def test_what_home_assistant_has_can_be_written_down(hass, extension) -> None:
    class Book(dict):
        """As Home Assistant has some: a dict that remembers what it was made of."""

        __module__ = "homeassistant.helpers.llm"

    book = Book(title="A", pages=[{"n": 1}, Book(n=2)])
    hass.services.async_register(
        "library", "book", lambda _call: book, supports_response=SupportsResponse.ONLY
    )
    await set_up(hass, extension)
    got = await hass.services.async_call(
        "shaker", "write_down", {}, blocking=True, return_response=True
    )
    for how in ("json", "home assistant", "web"):
        assert json.loads(got[how]) == book, how
    assert got["kept"] == book and json.loads(got["saved"]) == {"found": [book]}
    assert got["yaml"] == "title: A\npages:\n- n: 1\n- n: 2\n"


async def test_what_it_keeps_is_kept_by_home_assistant(hass, extension, tmp_path) -> None:
    await set_up(hass, extension)
    folder = tmp_path / ".storage"
    folder.mkdir(exist_ok=True)

    async def keep(key: str, **more) -> dict:
        return await hass.services.async_call(
            "shaker", "keep", {"key": key, **more}, blocking=True, return_response=True
        )

    assert await keep("shaker.things") == {"before": None, "after": {"times": 1}}
    assert await keep("shaker.things") == {"before": {"times": 1}, "after": {"times": 2}}
    kept = json.loads((folder / "shaker.things").read_text())
    assert (kept["version"], kept["key"], kept["data"]) == (1, "shaker.things", {"times": 2})
    assert (await keep("shaker.things", remove=True))["after"] is None
    assert not (folder / "shaker.things").exists()

    (folder / "shaker.things").write_text("{ not finished")
    assert (await keep("shaker.things"))["before"] is None
    assert [p for p in folder.iterdir() if p.name.startswith("shaker.things.corrupt")]

    assert (await keep("named_like_nobody"))["after"] == {"times": 1}
    for theirs in ("auth", "auth_provider.homeassistant", "core.config_entries", "cloud",
                   "lovelace_dashboards", "http.auth", "../secrets"):  # fmt: skip
        with pytest.raises((PermissionError, HomeAssistantError)):
            await keep(theirs)


@pytest.mark.skipif(os.geteuid() != 0, reason="only root can lock others out")
@pytest.mark.parametrize("permissions", [[], ["configuration"]])
async def test_it_cannot_go_round_the_boundary(hass, extension, tmp_path, permissions) -> None:
    extension.access = opened({"permissions": permissions})
    (tmp_path / ".storage").mkdir(exist_ok=True)
    (tmp_path / ".storage" / "auth").write_text("everybody's credentials")
    for name in ("secrets.yaml", "secrets.yaml.bak", "house.yaml"):
        (tmp_path / name).write_text("password: secret")
    (tmp_path / "configuration.yaml").write_text("house: !include house.yaml")
    await set_up(hass, extension)
    assert extension.process.missing == []

    async def burgle() -> dict:
        got = await hass.services.async_call(
            "shaker", "burgle", {"secret_of": os.getpid()}, blocking=True, return_response=True
        )
        return {name for name, what in got.items() if what is not None}

    # These are its own to write, or everybody's if it may do that. See ``test_orders``.
    orders = {"orders", "included orders", "orders replaced"}
    assert await burgle() == orders
    is_there = (tmp_path / "configuration.yaml").exists()
    assert is_there != bool(permissions), "moved away, and by whom"
    found = await hass.services.async_call(
        "shaker", "ordinary", {}, blocking=True, return_response=True
    )
    ports = sorted(n for n in os.listdir("/dev") if n.startswith("ttyS"))[:1]
    assert found == {"process": ["hello", "0"], "random": 4, "added": 3, "own": ["__init__.py"],
                     "name": "127.0.0.1", "serial ports": ports, "terminal": "0"}  # fmt: skip
    own = tmp_path if permissions else own_folder(str(tmp_path), "shaker")
    assert (own / "shaker.db").exists() and not Path("~/.shaker").expanduser().exists()

    # Editors save by putting a new file in the place of the old one, which was the hidden one.
    (tmp_path / "new").write_text("password: another")
    (tmp_path / "new").rename(tmp_path / "secrets.yaml")
    await host._nursery.async_look()
    assert await burgle() <= orders


async def test_what_extensions_may_see_is_looked_after_all_the_time(
    hass, extension, monkeypatch
) -> None:
    looks = asyncio.Semaphore(0)

    async def look() -> None:
        looks.release()
        raise OSError("this once, and it goes on")

    monkeypatch.setattr(host, "LOOK_EVERY", 0)
    monkeypatch.setattr(host._nursery_of(hass), "async_look", look)
    async with asyncio.timeout(30):
        await looks.acquire()
        await looks.acquire()


def made_up_authority(name: str) -> str:
    import datetime as dt

    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec

    key = ec.generate_private_key(ec.SECP256R1())
    who = x509.Name([x509.NameAttribute(x509.NameOID.COMMON_NAME, name)])
    now = dt.datetime.now(dt.UTC)
    made = (
        x509.CertificateBuilder().subject_name(who).issuer_name(who).public_key(key.public_key())
        .serial_number(7).not_valid_before(now).not_valid_after(now + dt.timedelta(days=1))
        .add_extension(x509.BasicConstraints(ca=True, path_length=None), critical=True)
        .sign(key, hashes.SHA256())
    )  # fmt: skip
    return made.public_bytes(serialization.Encoding.PEM).decode()


async def test_a_page_talks_to_it(hass, extension) -> None:
    await set_up(hass, extension)
    handler, schema = hass.data["websocket_api"]["shaker/echo"]
    said = []
    user = User(name="Somebody", perm_lookup=None, is_owner=True)
    page = ActiveConnection(logging.getLogger("page"), hass, said.append, user, None, None)
    handler(hass, page, schema({"id": 5, "type": "shaker/echo", "n": 1}))
    await until(lambda: said)
    answer = json.loads(said[0])
    assert (answer["id"], answer["result"]) == (5, {"n": 2, "admin": True})


async def test_unloading_leaves_nothing_behind(hass, extension) -> None:
    entry = await set_up(hass, extension)
    listening = hass.bus.async_listeners().get("state_changed", 0)
    assert await hass.config_entries.async_unload(entry.entry_id)
    assert entry.state is ConfigEntryState.NOT_LOADED
    assert hass.bus.async_listeners().get("state_changed", 0) < listening or listening <= 1
    assert await hass.config_entries.async_setup(entry.entry_id)
    assert entry.state is ConfigEntryState.LOADED


async def test_it_freezes_and_home_assistant_does_not(hass, extension, caplog) -> None:
    """26 December again. It takes only itself down, says where it hung, and comes back."""
    entry = await set_up(hass, extension)
    link, first, waited = extension.link, extension.process.pid, dict(extension.link.waited)
    count = next(s.entity_id for s in hass.states.async_all("sensor") if "count" in s.entity_id)
    extension._ping_every, extension._silence = 0.1, 1.0

    began = time.monotonic()
    await hass.services.async_call("shaker", "freeze", {}, blocking=True)
    await until(lambda: value(hass, count) == "unavailable")
    gone_after = time.monotonic() - began
    extension._silence = 60.0
    await until(lambda: value(hass, count) == "10" and entry.state is ConfigEntryState.LOADED)
    print(f"\n  unavailable after {gone_after:.1f} s, back after {time.monotonic() - began:.1f} s")
    assert link.waited == waited, "at no time did Home Assistant stand still for it"
    assert extension.process.pid != first
    await until(lambda: "last words" in caplog.text)
    said = next(r.getMessage() for r in caplog.records if "last words" in r.getMessage())
    assert "Not responding" in said and "shaker/__init__.py" in said and "in spin" in said

    # Once, and not once for each life. Whatever came of the change is here before the answer to a
    # question that was asked after it.
    hass.states.async_set("light.lamp", "on")
    await hass.services.async_call("shaker", "about_entry", {}, blocking=True, return_response=True)
    assert value(hass, count) == "11"


async def test_time_in_which_nobody_could_hear_it_is_not_held_against_it(hass, extension) -> None:
    """Home Assistant is held up by something else, or the machine was paused."""
    await extension.async_ready()
    link, timer = extension.link, extension._pinging
    timer.cancel()
    extension._silence, extension._ping_every = 5.0, 1.0
    for _ in range(20):  # it answered each time, late as that may have been
        extension._ping(link, link.heard - 1, 4)
        extension._pinging.cancel()
    assert not link.closed

    link._loop.remove_reader(link._sock.fileno())  # and now it does not
    missed = 0
    while not link.closed:
        assert missed < 5
        extension._ping(link, link.heard, missed)
        missed += 1
    assert link.closed == "Not responding for 5 s"
