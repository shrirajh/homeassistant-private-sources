"""One thing leads to another. So an extension with no permission goes through all that it can get
at, from what it is handed on and from each function on the list that takes no more than ``hass``,
and writes down every word on the way. There is a mark on all that is not for it."""

from __future__ import annotations

import datetime as dt
import json
import logging
from dataclasses import dataclass
from unittest.mock import MagicMock

import pytest

pytest.importorskip("homeassistant")

from homeassistant.auth import auth_manager_from_config
from homeassistant.core import State
from homeassistant.data_entry_flow import FlowHandler
from homeassistant.helpers import (
    device_registry,
    entity_registry,
    issue_registry,
    label_registry,
    restore_state,
)
from homeassistant.helpers.entity_component import EntityComponent
from homeassistant.setup import async_setup_component
from isolation.reviewed import LIST
from test_manager import AddOn, hass  # noqa: F401
from test_sight import SENSITIVE, Thing, add_entry_quietly, platform_of

from conftest import until

WALK = """
import asyncio, enum, inspect, json
from collections import deque
from importlib import import_module
from pathlib import Path

LISTED = json.loads(Path(__file__).with_name("listed.json").read_text())
LOOKS = ("as_", "async_all", "async_entries", "async_entity_ids", "async_get", "async_items",
         "async_list", "async_progress", "async_services", "async_domains", "async_loaded",
         "async_users", "get_", "items", "values", "keys", "listeners", "async_listeners")
NEVER = ("async_get_or_create",)
MEMBERS = {}
for kind, names in LISTED["members"].items():
    MEMBERS.setdefault(kind.rpartition(".")[2], []).extend(names)

async def async_setup(hass, config):
    said, seen, asked = [], set(), {"objects": 0, "functions": 0, "refused": 0}
    queue = deque([("hass", hass, 0)])

    def tell(way, text):
        if "xyzzy" in text.lower():
            said.append(f"{way}: {text[:200]}")

    async def ask(way, function, *args, depth=0):
        try:
            found = function(*args)
            if inspect.isawaitable(found):
                async with asyncio.timeout(3):
                    found = await found
        except (Exception, asyncio.CancelledError) as err:
            asked["refused"] += 1
            return tell(way + "!", f"{type(err).__name__}: {err}")
        asked["functions"] += 1
        queue.append((way, found, depth + 1))

    for module, names in LISTED["functions"].items():
        try:
            there = import_module(module)
        except Exception:
            continue
        for name in names:
            function = getattr(there, name, None)
            if function is None or name in NEVER:
                continue
            if (code := getattr(inspect.unwrap(function), "__code__", None)) is None:
                continue
            needs = code.co_argcount - len(inspect.unwrap(function).__defaults__ or ())
            if needs == 1 and code.co_varnames[0] == "hass" and not code.co_kwonlyargcount:
                await ask(f"{module}.{name}()", function, hass)
    for key in (*LISTED["kept"], *config["tryout"]["keys"]):
        try:
            queue.append((f"data[{key}]", hass.data[key], 1))
        except Exception as err:
            tell(f"data[{key}]!", str(err))

    async def walk():
        while queue:
            way, it, depth = queue.popleft()
            if isinstance(it, (str, bytes)):
                tell(way, str(it))
                continue
            if it is None or isinstance(it, (bool, int, float, enum.Enum)) or depth > 7:
                continue
            ident = getattr(it, "_psm_id", None) or f"here {id(it)}"
            if ident in seen or inspect.ismodule(it) or inspect.isfunction(it) or isinstance(it, type):
                continue
            seen.add(ident)
            keep.append(it)
            asked["objects"] += 1
            if asked["objects"] % 50 == 0:
                await asyncio.sleep(0)
            for how in (str, repr):
                try:
                    tell(f"{how.__name__}({way})", how(it))
                except Exception as err:
                    tell(way + "!", str(err))
            try:
                inside = list(it.items()) if hasattr(it, "items") else list(it) if hasattr(
                    it, "__iter__") else []
            except Exception as err:
                tell(way + "!", str(err))
                inside = []
            for n, one in enumerate(inside[:60]):
                queue.append((f"{way}[{n}]", one, depth + 1))
            names = {n for c in type(it).__mro__ for n in MEMBERS.get(c.__name__, ())}
            for name in sorted(names):
                try:
                    one = getattr(it, name)
                except Exception as err:
                    tell(f"{way}.{name}!", str(err))
                    continue
                if callable(one):
                    if name.startswith(LOOKS) and name not in NEVER:
                        await ask(f"{way}.{name}()", one, depth=depth)
                else:
                    queue.append((f"{way}.{name}", one, depth + 1))

    keep = []

    async def go():
        try:
            await walk()
        except Exception as err:
            said.append(f"it broke: {err!r}")
        hass.bus.async_fire("tryout_said", {"said": said, "asked": asked})

    hass.async_create_background_task(go(), "walk")
    return True
"""


@dataclass
class Heard:
    what: str


async def _marked(hass) -> None:  # noqa: F811
    """Something of everything, and the mark on all of it."""
    hass.http = MagicMock()  # they have addresses, which are of no interest here
    for name in ("person", "zone", "persistent_notification", "webhook", "tag"):
        assert await async_setup_component(hass, name, {
            "person": {"person": [{"id": "x", "name": "Xyzzy Smith"}]},
            "zone": {"zone": [{"name": "Xyzzy school", "latitude": 1, "longitude": 2}]},
        }.get(name, {name: {}})), name  # fmt: skip
    hass.http = None
    entry = await add_entry_quietly(hass, "demo")
    entry = hass.config_entries.async_get_entry(entry.entry_id)
    object.__setattr__(entry, "data", {"password": "xyzzy"})
    for domain in ("light", "lock", "camera"):
        hass.config.components.add(domain)
        hass.data[domain] = EntityComponent(logging.getLogger(__name__), domain, hass)
        platform = platform_of(hass, domain, "demo")
        platform.config_entry = entry
        thing = Thing("Xyzzy", "Xyzzy device", members=("light.xyzzy",))
        await platform.async_add_entities([thing])
    entities = entity_registry.async_get(hass)
    gone = entities.async_get_or_create("lock", "demo", "xyzzy gone", config_entry=entry)
    entities.async_remove(gone.entity_id)
    device = device_registry.async_get(hass).async_get_or_create(
        config_entry_id=entry.entry_id, identifiers={("demo", "xyzzy old")}, name="Xyzzy old"
    )
    device_registry.async_get(hass).async_remove_device(device.id)
    label_registry.async_get(hass).async_create("Nice")
    stored = restore_state.async_get(hass)
    kept = next(
        k
        for n in ("last_states", "last_states_by_entity_id")
        if (k := getattr(stored, n, None)) is not None
    )
    for name in ("light.xyzzy", "light.xyzzy_gone"):
        kept[name] = restore_state.StoredState(
            State(name, "on", {"friendly_name": "Xyzzy"}), None, dt.datetime.now(dt.UTC)
        )
    issue_registry.async_create_issue(
        hass, "demo", "locked", is_fixable=False, severity=issue_registry.IssueSeverity.ERROR,
        translation_key="locked", translation_placeholders={"entity": "lock.xyzzy"})  # fmt: skip
    from homeassistant.components import persistent_notification, webhook

    persistent_notification.async_create(hass, "Xyzzy is at the door", "Xyzzy")

    async def handler(*_args) -> None:
        return None

    webhook.async_register(hass, "demo", "Xyzzy", "xyzzy-hook", handler)
    flow = FlowHandler()
    flow.hass, flow.handler, flow.flow_id = hass, "demo", "one"
    flow.context = {"source": "zeroconf", "title_placeholders": {"name": "Xyzzy lock"}}
    flow.init_data = {"password": "xyzzy"}
    hass.config_entries.flow._async_add_flow_progress(flow)
    hass.auth = await auth_manager_from_config(hass, [], [])
    await hass.auth.async_create_user("Xyzzy Smith")
    hass.data["demo"] = {"token": "xyzzy"}
    # In something that anybody may look into, and in a list of that as well.
    hass.data["entity_components"]["xy"] = [Heard("Xyzzy, open the door")]
    hass.states.async_set("sensor.xyzzy", "xyzzy", {"of": "xyzzy"})


@pytest.mark.asyncio
@pytest.mark.parametrize("may", [False, True], ids=["nothing", "everything"])
async def test_nothing_that_it_can_get_at_leads_to_what_is_not_for_it(hass, tmp_path, may) -> None:  # noqa: F811
    listed = json.loads(LIST.read_text())
    listed = {
        "functions": {m: list(fs) for m, fs in listed["functions"].items()},
        "members": {c: list(ms) for c, ms in listed["members"].items()}, "kept": listed["kept"],
    }  # fmt: skip
    heard: list = []
    hass.bus.async_listen("tryout_said", lambda e: heard.append(e.data))
    access = {"see": {"ha": "all", "ext": "all", "sens": list(SENSITIVE)}} if may else {}
    AddOn(tmp_path).install("1.0.0", access=access, open_=False)
    code = tmp_path / "psm_isolated/tryout/custom_components/tryout"
    (code / "__init__.py").write_text(WALK)
    (code / "listed.json").write_text(json.dumps(listed))
    await _marked(hass)
    keys = [str(k) for k in hass.data]
    assert await async_setup_component(hass, "tryout", {"tryout": {"keys": keys}})
    await until(lambda: heard, 90)
    said = heard[0]["said"]
    print("\n".join(said))
    if not may:
        assert not said
        return
    # It does find what there is, or the other half of this would say nothing.
    for one in ("light.xyzzy", "Xyzzy device", "lock.demo_xyzzy_gone", "light.xyzzy_gone"):
        assert any(one in line for line in said), one
    for one in ("password", "xyzzy-hook", "at the door", "token", "open the door"):
        assert not [line for line in said if one in line], one
