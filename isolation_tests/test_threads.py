"""Home Assistant has functions that are for threads. They wait for the loop, and would for ever if
they ran there, which is where all runs that an extension calls."""

from __future__ import annotations

import ast
import json
from pathlib import Path

import pytest

pytest.importorskip("homeassistant")

import homeassistant
from isolation.objects import FOR_THREADS
from test_manager import AddOn, add_entry, hass  # noqa: F401

from conftest import until

CODE = """
import asyncio

async def async_setup_entry(hass, entry):
    from homeassistant.helpers import issue_registry
    said, heard = {}, []

    def there_is(name, what):
        try:
            said[name] = str(what())
        except Exception as err:
            said[name] = f"{type(err).__name__}: {err}"

    def go(where):
        there_is(f"{where} register", lambda: hass.services.register(
            "tryout", where, lambda call: heard.append(call.data["by"])))
        there_is(f"{where} call", lambda: hass.services.call(
            "tryout", where, {"by": where}, blocking=True))
        call = hass.services.call
        there_is(f"{where} call, kept", lambda: call("tryout", where, {"by": "kept"}, blocking=True))
        there_is(f"{where} actions", lambda: sorted(hass.services.services["tryout"]))
        there_is(f"{where} remove", lambda: hass.services.remove("tryout", where))
        there_is(f"{where} listen", lambda: hass.bus.listen("tryout_x", print)())
        there_is(f"{where} listen once", lambda: hass.bus.listen_once("tryout_x", print)())
        there_is(f"{where} listeners", lambda: "homeassistant_stop" in hass.bus.listeners)
        there_is(f"{where} set", lambda: hass.states.set("tryout.a", where))
        there_is(f"{where} all", lambda: [s.state for s in hass.states.all("tryout")])
        there_is(f"{where} ids", lambda: hass.states.entity_ids("tryout"))
        there_is(f"{where} remove state", lambda: hass.states.remove("tryout.a"))
        there_is(f"{where} issue", lambda: issue_registry.create_issue(
            hass, "tryout", "x", is_fixable=False, translation_key="x",
            severity=issue_registry.IssueSeverity.WARNING))
        there_is(f"{where} no issue", lambda: issue_registry.delete_issue(hass, "tryout", "x"))

    async def later():
        await hass.async_add_executor_job(go, "thread")
        go("loop")
        hass.bus.async_fire("tryout_said", {"said": said, "heard": heard})
    hass.async_create_background_task(later(), "later")
    return True

async def async_unload_entry(hass, entry):
    return True
"""


async def test_nobody_waits_for_himself(hass, tmp_path) -> None:  # noqa: F811
    told = []
    hass.bus.async_listen("tryout_said", lambda e: told.append(e.data))
    AddOn(tmp_path).install("1.0.0", access={}, open_=False)
    (tmp_path / "psm_isolated/tryout/custom_components/tryout/__init__.py").write_text(CODE)
    await add_entry(hass)
    await until(lambda: told)
    for where in ("thread", "loop"):
        said = {n.removeprefix(f"{where} "): w for n, w in told[0]["said"].items()
                if n.startswith(where)}  # fmt: skip
        # Nobody may wait in the loop for what takes its time there.
        called = "None" if where == "thread" else (
            "RuntimeError: Cannot be called from within the event loop")  # fmt: skip
        assert said == {
            "register": "None", "call": called, "call, kept": called, "actions": f"['{where}']",
            "remove": "None", "listen": "None", "listen once": "None", "listeners": "True",
            "set": "None", "all": f"['{where}']", "ids": "['tryout.a']", "remove state": "True",
            "issue": "None", "no issue": "None",
        }  # fmt: skip
    assert told[0]["heard"] == ["thread", "kept"]


def test_there_are_no_others_that_wait() -> None:
    """Of those on the list, by what their code says."""
    from isolation import reviewed

    listed = json.loads(Path(reviewed.__file__).with_name("reviewed.json").read_text("utf-8"))
    named = {(place.rpartition(".")[2], name) for part in ("functions", "members")
             for place, names in listed[part].items() for name in names}  # fmt: skip
    found = set()
    for path in Path(homeassistant.__file__).parent.rglob("*.py"):
        text = path.read_text("utf-8")
        if "threadsafe(" not in text or ".result(" not in text:
            continue
        module = path.parent.name if path.stem == "__init__" else path.stem
        look = [(module, node) for node in ast.parse(text).body]
        while look:
            place, node = look.pop()
            if isinstance(node, ast.ClassDef):
                look += [(node.name, inner) for inner in node.body]
            elif isinstance(node, ast.FunctionDef):
                body = ast.get_source_segment(text, node) or ""
                if "threadsafe(" in body and ".result(" in body:
                    found.add((place, node.name))
    assert found & named == FOR_THREADS & found
    assert len(FOR_THREADS & found) >= len(FOR_THREADS) - 1


PAST = """
import asyncio
import functools
import threading
from datetime import timedelta

async def async_setup_entry(hass, entry):
    from homeassistant.components.recorder import get_instance, history, statistics
    from homeassistant.util import dt as dt_util
    said, heard = {}, []
    recorder, now = get_instance(hass), dt_util.utcnow()
    which = (hass, now - timedelta(hours=1), now + timedelta(hours=1),
             ["sensor.lamp", "sensor.safe"])

    def read():
        found = history.get_significant_states(*which, significant_changes_only=False)
        return {name: [s.state for s in states] for name, states in found.items()}

    async def there_is(name, what):
        try:
            said[name] = await what()
        except Exception as err:
            said[name] = f"{type(err).__name__}: {err}"

    async def on_the_loop():
        return read()

    async def handed_over():
        found = await recorder.async_add_executor_job(history.get_significant_states, *which)
        return {name: [s.state for s in states] for name, states in found.items()}

    async def at_once():
        found = await asyncio.gather(*(recorder.async_add_executor_job(read) for _ in range(12)))
        return [f == found[0] for f in found] == [True] * 12 and len(found[0])

    async def later():
        await there_is("its own function", lambda: recorder.async_add_executor_job(read))
        await there_is("one with its arguments", lambda: recorder.async_add_executor_job(
            functools.partial(read)))
        await there_is("handed over", handed_over)
        await there_is("a thread of its own", lambda: hass.async_add_executor_job(read))
        await there_is("on the loop", on_the_loop)
        await there_is("at once", at_once)
        await there_is("statistics", lambda: recorder.async_add_executor_job(
            lambda: statistics.statistics_during_period(
                hass, now, None, {"sensor.lamp"}, "hour", None, {"mean"})))
        await there_is("where", lambda: recorder.async_add_executor_job(
            lambda: threading.current_thread() is threading.main_thread()))
        hass.bus.async_fire("tryout_said", {"said": said, "heard": heard})

    def rings(event):
        heard.append(threading.current_thread() is threading.main_thread())
        asyncio.run_coroutine_threadsafe(later(), hass.loop)

    hass.bus.async_listen("tryout_ring", rings)
    return True

async def async_unload_entry(hass, entry):
    return True
"""


async def test_the_past_is_read_in_a_thread(hass, tmp_path) -> None:  # noqa: F811
    """Home Assistant does not let anybody read its database on the loop, and has a few threads for
    it. An extension in a process of its own is served by the loop."""
    from homeassistant.components.recorder import get_instance
    from homeassistant.helpers.recorder import async_initialize_recorder
    from homeassistant.setup import async_setup_component

    lamp = {"ha": "list", "rules": [["allow", "entity", "sensor.lamp"]]}
    AddOn(tmp_path).install("1.0.0", access={"see": lamp}, open_=False)
    (tmp_path / "psm_isolated/tryout/custom_components/tryout/__init__.py").write_text(PAST)

    async_initialize_recorder(hass)
    settings = {"db_url": f"sqlite:///{tmp_path}/past.db", "commit_interval": 0}
    assert await async_setup_component(hass, "recorder", {"recorder": settings})
    for number in ("1", "2"):
        hass.states.async_set("sensor.lamp", number)
        hass.states.async_set("sensor.safe", number)
    await hass.async_block_till_done()
    await get_instance(hass).async_block_till_done()

    told = []
    hass.bus.async_listen("tryout_said", lambda e: told.append(e.data))
    await add_entry(hass)
    hass.bus.async_fire("tryout_ring")
    await until(lambda: told)
    lamp = {"sensor.lamp": ["1", "2"]}
    said = told[0]["said"]
    assert said.pop("on the loop").startswith("RuntimeError: "), "as anywhere else"
    assert said == {
        "its own function": lamp, "one with its arguments": lamp, "handed over": lamp, "a thread of its own": lamp, "at once": 1,
        "statistics": {}, "where": False,
    }  # fmt: skip
    assert told[0]["heard"] == [False], "nor does a plain function hold up the loop over there"


def test_there_are_no_others_that_read_the_database() -> None:
    from isolation import reviewed, trace
    from isolation.objects import READ_THE_DATABASE

    listed = json.loads(Path(reviewed.__file__).with_name("reviewed.json").read_text("utf-8"))
    source = trace.Source(Path(homeassistant.__file__).parents[1])
    found = {
        (module.rpartition(".")[2], name)
        for part in ("functions", "here", "by_name")
        for module, names in listed[part].items() for name in names
        if isinstance(source.node(module, name), ast.FunctionDef)
        and "homeassistant.helpers.recorder:session_scope"
        in source.follow([f"{module}:{name}"]).functions
    }  # fmt: skip
    assert found == READ_THE_DATABASE
