"""A real Home Assistant core on one side, and an ordinary integration in a process on the other."""

from __future__ import annotations

import asyncio
import os
import shutil
import sys
import time
from pathlib import Path
from types import SimpleNamespace

import pytest

pytest.importorskip("homeassistant")

from homeassistant import bootstrap, loader
from homeassistant.config_entries import ConfigEntries, ConfigEntry, ConfigEntryState
from homeassistant.core import Context, HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import device_registry, entity_registry
from homeassistant.helpers.dispatcher import async_dispatcher_connect, async_dispatcher_send
from isolation import host

pytestmark = pytest.mark.asyncio
CODE = Path(__file__).parent / "extension"


async def until(true, within: float = 8.0) -> None:
    end = time.monotonic() + within
    while not true():
        assert time.monotonic() < end, "it never happened"
        await asyncio.sleep(0.02)


@pytest.fixture
def code(tmp_path: Path) -> Path:
    """What a manager would have installed: the extension aside, and a stand-in in its place."""
    code = tmp_path / "isolated" / "custom_components" / "shaker"
    shutil.copytree(CODE, code, ignore=shutil.ignore_patterns("__pycache__"))
    host.write_stand_in(code, tmp_path / "custom_components" / "shaker", helper="")
    for path in (tmp_path / "custom_components").rglob("*.py"):
        path.write_text(path.read_text().replace("from .isolation", "from isolation"))
    return code.parents[1]


@pytest.fixture
async def hass(tmp_path: Path, code: Path):
    hass = HomeAssistant(str(tmp_path))
    hass.config.skip_pip = True
    loader.async_setup(hass)
    hass.config_entries = ConfigEntries(hass, {})
    assert await bootstrap.async_load_base_functionality(hass)
    await hass.async_start()
    yield hass
    await hass.async_stop(force=True)
    for name in [n for n in sys.modules if n.startswith("custom_components")]:
        del sys.modules[name]


@pytest.fixture
async def extension(hass: HomeAssistant, code: Path):
    it = host.Extension(
        hass,
        "shaker",
        code,
        silence=1.0,
        ping_every=0.1,
        remote=("homeassistant.util.ssl",),
        environment=lambda room: {"PSM_TEST_ROOM": str(room)},
    )
    yield it
    await it.async_stop()


async def set_up(hass: HomeAssistant, extension) -> ConfigEntry:
    hass.states.async_set("light.lamp", "off")
    entry = ConfigEntry(
        version=1, minor_version=1, domain="shaker", title="Shaker", source="user", unique_id=None,
        data={"start": 10}, options={}, discovery_keys={}, subentries_data=None,
    )  # fmt: skip
    await hass.config_entries.async_add(entry)
    await hass.async_block_till_done()
    return entry


def value(hass: HomeAssistant, name: str) -> str:
    return hass.states.get(name).state


async def test_an_ordinary_integration_runs_elsewhere_and_shows_here(hass, extension) -> None:
    entry = await set_up(hass, extension)
    assert entry.state is ConfigEntryState.LOADED, entry.reason
    count = next(s for s in hass.states.async_all("sensor") if s.name.endswith("Count"))
    assert count.state == "10" and count.name == "The shaker Count"
    assert count.attributes["pid"] == extension.process.pid != os.getpid()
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
    assert answer == {"pid": extension.process.pid, "state": "off", "from": "State",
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
    async_dispatcher_connect(hass, "shaker_says", callback(lambda word: heard.append(word)))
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
    page = SimpleNamespace(
        user=SimpleNamespace(is_admin=True),
        send_result=lambda ident, result: said.append((ident, result)),
    )
    handler(hass, page, schema({"id": 5, "type": "shaker/echo", "n": 1}))
    await until(lambda: said)
    assert said == [(5, {"n": 2, "admin": True})]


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
    first = extension.process.pid
    count = next(s.entity_id for s in hass.states.async_all("sensor") if "count" in s.entity_id)

    worst, last = 0.0, time.monotonic()
    await hass.services.async_call("shaker", "freeze", {}, blocking=True)
    began = time.monotonic()
    gone_after = back_after = None
    while back_after is None:
        await asyncio.sleep(0.001)
        now = time.monotonic()
        worst, last = max(worst, now - last - 0.001), now
        assert now - began < 25
        if gone_after is None and value(hass, count) == "unavailable":
            gone_after = now - began
        elif gone_after and extension.runtime and entry.state is ConfigEntryState.LOADED:
            if value(hass, count) == "10":
                back_after = now - began
    print(f"\n  unavailable after {gone_after:.1f} s, back after {back_after:.1f} s, "
          f"longest Home Assistant was held up: {worst * 1000:.0f} ms")  # fmt: skip
    assert worst < 0.25
    assert extension.process.pid != first
    said = next(r.getMessage() for r in caplog.records if "last words" in r.getMessage())
    assert "Not responding" in said and "shaker/__init__.py" in said and "in spin" in said

    # Once, and not once for each life.
    hass.states.async_set("light.lamp", "on")
    await until(lambda: value(hass, count) == "11")
    await asyncio.sleep(0.2)
    assert value(hass, count) == "11"
