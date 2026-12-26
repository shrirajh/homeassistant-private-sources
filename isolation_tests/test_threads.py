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
