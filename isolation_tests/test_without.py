"""Home Assistant changes what it does not mean for others, without notice. For each of its names
that the helper goes by: with that one gone, everything works all the same, or one part does not
and says so."""

from __future__ import annotations

import builtins
import importlib
import os
import sys
from pathlib import Path

import pytest

pytest.importorskip("homeassistant")

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.helpers import issue_registry
from homeassistant.setup import async_setup_component
from taken_away import put_back, take_away, used
from test_manager import AddOn, about, add_entry, hass  # noqa: F401

from conftest import HELPER, until

pytestmark = pytest.mark.asyncio

#: Without these there could be no integrations at all, wherever they run.
FOR_ALL = {
    "homeassistant.config_entries", "homeassistant.config_entries.ConfigEntry",
    "homeassistant.config_entries.ConfigEntryState", "homeassistant.config_entries.ConfigFlow",
    "homeassistant.core", "homeassistant.core.Event", "homeassistant.core.HomeAssistant",
    "homeassistant.core.callback",
    "homeassistant.exceptions", "homeassistant.exceptions.ConfigEntryNotReady",
}  # fmt: skip


@pytest.fixture
def without(tmp_path: Path, hass: HomeAssistant):  # noqa: F811
    """Here, and in the process that those of all extensions are copies of."""
    real = builtins.__import__

    def begin(name: str) -> None:
        path = tmp_path / "custom_components/psm_reloader/isolation/nursery.py"
        text = path.read_text()
        first = f"import taken_away; taken_away.take_away({name!r}); from isolation import nursery"
        assert text.count("from isolation import nursery;") == 1
        text = text.replace(
            '"import sys; sys.path.insert(0, sys.argv.pop(1)); from isolation import nursery;',
            f'"import sys; sys.path.insert(0, sys.argv.pop(1)); '
            f'sys.path.append({str(Path(__file__).parent)!r}); {first};',
        )  # fmt: skip
        assert "taken_away" in text
        path.write_text(text)
        take_away(name)

    yield begin
    put_back(real)


def missing() -> dict[str, str]:
    return sys.modules["custom_components.psm_reloader.isolation.parts"].missing


@pytest.mark.parametrize("name", used(HELPER))
async def test_without_one_name_there_is_one_thing_less(hass, tmp_path, without, name) -> None:  # noqa: F811
    AddOn(tmp_path).install("1.0.0")
    without(name)
    assert await async_setup_component(hass, "psm_reloader", {}), "whatever is missing"
    entry = await add_entry(hass)
    if name in FOR_ALL:
        assert "isolation" in missing()
        return
    print(name, "->", entry.state.value, sorted(missing()))
    assert entry.state is ConfigEntryState.LOADED, (entry.reason, missing())
    found = await about(hass)
    assert found["version"] == "1.0.0"
    kept = {"history"} if name.startswith("homeassistant.helpers.storage") else set()
    assert len(missing().keys() - {"speed"} - kept) <= 1, "and not what has nothing to do with it"


def issues(hass: HomeAssistant) -> dict:  # noqa: F811
    return {ident: issue for (domain, ident), issue in issue_registry.async_get(hass).issues.items()
            if domain == "psm_reloader"}  # fmt: skip


async def test_what_does_not_work_is_in_the_repairs(hass, tmp_path, without) -> None:  # noqa: F811
    AddOn(tmp_path).install("1.0.0")
    without("homeassistant.util.dt")
    await async_setup_component(hass, "psm_reloader", {})
    await add_entry(hass)
    await until(lambda: "parts_missing" in issues(hass))
    [issue] = issues(hass).values()
    assert "wrong time zone" in issue.translation_placeholders["parts"] and not issue.is_fixable


@pytest.mark.parametrize("broken", ["host.py", "guest.py", "objects.py"])
async def test_what_is_off_can_run_inside_for_the_time_being(hass, tmp_path, broken) -> None:  # noqa: F811
    """Whether that shows while the helper is loaded, or not before the first process."""
    AddOn(tmp_path).install("1.0.0")
    path = tmp_path / "custom_components/psm_reloader/isolation" / broken
    text = path.read_text()
    path.write_text(text + "\nraise AttributeError('Home Assistant has changed')\n")
    assert await async_setup_component(hass, "psm_reloader", {})
    entry = await add_entry(hass)
    assert entry.state is not ConfigEntryState.LOADED, "and does not run where nothing limits it"
    await until(lambda: "not_isolated" in issues(hass))
    issue = issues(hass)["not_isolated"]
    assert issue.is_fixable and issue.data["domains"] == "tryout"
    assert "Home Assistant has changed" in issue.data["why"] or broken == "guest.py"

    repairs = importlib.import_module("custom_components.psm_reloader.repairs")
    flow = await repairs.async_create_fix_flow(hass, "not_isolated", issue.data)
    flow.hass = hass
    form = await flow.async_step_init()
    assert form["type"] == "form" and form["data_schema"]({"domains": []}) == {"domains": []}
    done = await flow.async_step_init({"domains": ["tryout"]})
    assert done["type"] == "create_entry"
    assert entry.state is ConfigEntryState.LOADED, entry.reason
    assert (await about(hass))["pid"] == os.getpid(), "at once, and here"
    count = hass.states.async_all("sensor")
    assert count and count[0].state != "unavailable"
    await until(lambda: issues(hass).keys() == {"inside"})

    # For as long as nothing has changed that could mend it.
    stand_in = sys.modules["custom_components.psm_reloader.isolation.stand_in"]
    versions = (tmp_path / "psm_isolated/tryout/inside").read_text()
    stand_in.look_again(tmp_path, versions)
    assert stand_in.all_inside(tmp_path) == ["tryout"]
    stand_in.look_again(tmp_path, "2030.1.0 1.3.0")
    assert stand_in.all_inside(tmp_path) == []
