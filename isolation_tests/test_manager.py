"""The helper in a real Home Assistant core, with an integration as the add-on installs it."""

from __future__ import annotations

import asyncio
import json
import logging
import os
import shutil
import sys
from pathlib import Path

import pytest

pytest.importorskip("homeassistant")

from homeassistant import bootstrap, loader
from homeassistant.config_entries import ConfigEntries, ConfigEntry, ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component

from psm.content import Category, Plan, Targets
from psm.isolate import apart, together, write_settings

from conftest import HELPER, until

pytestmark = pytest.mark.asyncio

CODE = """
import os
from homeassistant.core import SupportsResponse

async def reach(hass, place):
    import asyncio, aiohttp
    from homeassistant.helpers.aiohttp_client import async_get_clientsession
    how, _, where = place.partition(" ")
    try:
        if how == "web":
            async with async_get_clientsession(hass).get(f"http://{{where}}/") as answer:
                return await answer.text()
        if how == "program":
            code = f"import urllib.request as r; print(r.urlopen('http://{{where}}/').read().decode())"
            it = await asyncio.create_subprocess_exec(
                __import__("sys").executable, "-c", code, stdout=-1, stderr=-1)
            out, err = await it.communicate()
            return out.decode().strip() or err.decode().strip().splitlines()[-1]
        host, _, port = where.rpartition(":")
        reader, writer = await asyncio.open_connection(host, int(port))
        writer.close()
        return "connected"
    except (OSError, aiohttp.ClientError) as err:
        return type(err).__name__ + ": " + str(err)

async def async_setup(hass, config):
    hass.data["tryout"] = {{"setups": hass.data.get("tryout", {{}}).get("setups", 0) + 1}}

    async def about(call):
        found = {{"version": "{version}", "pid": os.getpid(), "setups": hass.data["tryout"]["setups"],
                 "yaml": dict(config.get("tryout") or {{}})}}
        if module := call.data.get("module"):
            from importlib import import_module
            try:
                found["module"] = str(import_module(module).get_info(hass))
            except PermissionError as err:
                found["module"] = f"refused: {{err}}"
            except Exception as err:
                found["module"] = type(err).__name__
        if name := call.data.get("imports"):
            found["imports"] = __import__(name).WORD
        if name := call.data.get("write"):
            with open(hass.config.path(name), "w") as file:
                file.write("x")
        if call.data.get("page"):
            from aiohttp import web
            from homeassistant.components.http import HomeAssistantView

            class Page(HomeAssistantView):
                url, extra_urls, name = "/tryout", ["/tryout/{{rest:.*}}"], "tryout"

                async def get(self, request, rest=""):
                    return web.Response(body=b"x" * int(rest))

            hass.http.register_view(Page())
        if places := call.data.get("reach"):
            found["reach"] = {{p: await reach(hass, p) for p in places}}
        if path := call.data.get("exists"):
            found["exists"] = os.path.exists(path)
        if name := call.data.get("holds"):
            with open(os.environ[name]) as file:
                found["holds"] = file.read()
        if key := call.data.get("data"):
            try:
                found["data"] = str(hass.data[key])
            except PermissionError as err:
                found["data"] = f"refused: {{err}}"
        if action := call.data.get("action"):
            try:
                await hass.services.async_call(action, "x", {{}}, blocking=True)
            except PermissionError as err:
                found["action"] = f"refused: {{err}}"
            except Exception as err:
                found["action"] = type(err).__name__
        return found

    hass.services.async_register("tryout", "about", about, supports_response=SupportsResponse.ONLY)
    return True

async def async_setup_entry(hass, entry):
    if "{version}".endswith("broken"):
        raise RuntimeError("it is broken")
    await hass.config_entries.async_forward_entry_setups(entry, ["sensor"])
    return True

async def async_unload_entry(hass, entry):
    return await hass.config_entries.async_unload_platforms(entry, ["sensor"])
"""

SENSOR = """
from homeassistant.components.sensor import SensorEntity

class Version(SensorEntity):
    _attr_name, _attr_unique_id, _attr_native_value = "Tryout version", "version", "{version}"

async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([Version()])
"""


class AddOn:
    """What it does with files, without the repositories."""

    def __init__(self, config: Path) -> None:
        self.targets = Targets(config, config / "addons")
        self.config = config

    def install(
        self, version: str, *, isolated: bool = True, access: dict | None = None,
        machine: str | None = None, requirements: list[str] | None = None,
    ) -> None:  # fmt: skip
        source = self.config / "source"
        shutil.rmtree(source, ignore_errors=True)
        source.mkdir()
        (source / "manifest.json").write_text(
            json.dumps({"domain": "tryout", "name": "Tryout", "version": version, "codeowners": [],
                        "config_flow": True, "documentation": "https://example.invalid",
                        "iot_class": "local_push", "requirements": requirements or []}))  # fmt: skip
        text = CODE.format(version=version)
        (source / "__init__.py").write_text(text)
        (source / "sensor.py").write_text(SENSOR.format(version=version))
        (source / "config_flow.py").write_text(
            "from homeassistant.config_entries import ConfigFlow\n\n\n"
            "class TryoutFlow(ConfigFlow, domain='tryout'):\n    VERSION = 1\n"
        )
        root = self.config / "custom_components" / "tryout"
        files = [(p, root / p.name) for p in source.iterdir()]
        plan = Plan(Category.INTEGRATION, files, swap_roots=(root,), domains=("tryout",))
        scratch = self.config / "scratch"
        shutil.rmtree(scratch, ignore_errors=True)
        plan = apart(plan, self.targets, scratch) if isolated else together(plan, self.targets)
        for one in plan.swap_roots:
            shutil.rmtree(one, ignore_errors=True)
        for path, target in plan.files:
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(path, target)
        if isolated:
            write_settings(self.targets, "tryout", access or {}, machine)
        else:
            shutil.rmtree(self.config / "psm_isolated" / "tryout", ignore_errors=True)


@pytest.fixture
def add_on(tmp_path: Path) -> AddOn:
    return AddOn(tmp_path)


@pytest.fixture
async def hass(tmp_path: Path):
    shutil.copytree(
        HELPER,
        tmp_path / "custom_components" / "psm_reloader",
        ignore=shutil.ignore_patterns("__pycache__"),
    )
    hass = HomeAssistant(str(tmp_path))
    hass.config.skip_pip = True
    loader.async_setup(hass)
    hass.config_entries = ConfigEntries(hass, {})
    assert await bootstrap.async_load_base_functionality(hass)
    hass.config.components |= {"http", "websocket_api"}  # not needed, and would want a port
    await hass.async_start()
    yield hass
    await hass.async_stop(force=True)
    for name in [n for n in sys.modules if n.startswith("custom_components")]:
        del sys.modules[name]


async def add_entry(hass: HomeAssistant, domain: str = "tryout") -> ConfigEntry:
    entry = ConfigEntry(
        version=1, minor_version=1, domain=domain, title=domain, source="user", unique_id=None,
        data={}, options={}, discovery_keys={}, subentries_data=None,
    )  # fmt: skip
    await hass.config_entries.async_add(entry)
    await hass.async_block_till_done()
    return entry


async def about(hass: HomeAssistant, **data) -> dict:
    return await hass.services.async_call(
        "tryout", "about", data, blocking=True, return_response=True
    )


def helper():
    return sys.modules["custom_components.psm_reloader"]


async def test_it_starts_with_home_assistant_and_ends_with_it(hass, add_on) -> None:
    add_on.install("1.0.0")
    entry = await add_entry(hass)
    assert entry.state is ConfigEntryState.LOADED, entry.reason
    assert "psm_reloader" in hass.config.components, "as something that it depends on"
    found = await about(hass)
    [(domain, told)] = (await hass.data["psm_reloader"]["manager"].async_about()).items()
    assert domain == "tryout" and told["running"] and told["memory"] > 1 << 20
    assert found["version"] == "1.0.0" and found["pid"] in (told["pid"], 1) != os.getpid()
    await hass.async_stop(force=True)
    await until(lambda: not Path(f"/proc/{told['pid']}").exists())


async def test_an_update_needs_no_permission_and_no_restart(hass, add_on, caplog) -> None:
    add_on.install("1.0.0")
    entry = await add_entry(hass)
    assert hass.states.get("sensor.tryout_version").state == "1.0.0"
    add_on.install("2.0.0")
    result = await helper().async_reload_integration(hass, "tryout")
    assert result == {"domain": "tryout", "version": "2.0.0", "entries": 1, "isolated": True}
    assert entry.state is ConfigEntryState.LOADED
    found = await about(hass)
    assert (found["version"], found["setups"]) == ("2.0.0", 1), "nothing is left of the first"
    assert hass.states.get("sensor.tryout_version").state == "2.0.0"
    assert "Detected blocking call" not in caplog.text


async def test_an_update_that_does_not_start_is_told_and_the_next_one_does(hass, add_on) -> None:
    add_on.install("1.0.0")
    entry = await add_entry(hass)
    add_on.install("2.0.0-broken")
    with pytest.raises(helper().ReloadError, match="tryout failed to set up"):
        await helper().async_reload_integration(hass, "tryout")
    assert entry.state is ConfigEntryState.SETUP_ERROR
    add_on.install("3.0.0")
    assert (await helper().async_reload_integration(hass, "tryout"))["entries"] == 1
    assert hass.states.get("sensor.tryout_version").state == "3.0.0"


async def test_one_that_is_new_is_there_without_a_restart(hass, add_on) -> None:
    assert await async_setup_component(hass, "psm_reloader", {})
    add_on.install("1.0.0")
    result = await helper().async_reload_integration(hass, "tryout")
    assert (result["entries"], result["isolated"]) == (0, True)
    assert (await add_entry(hass)).state is ConfigEntryState.LOADED


async def test_one_from_the_configuration_file_goes_on_with_that(hass, add_on) -> None:
    add_on.install("1.0.0")
    assert await async_setup_component(hass, "tryout", {"tryout": {"colour": "red"}})
    add_on.install("2.0.0")
    await helper().async_reload_integration(hass, "tryout")
    found = await about(hass)
    assert (found["version"], found["yaml"]) == ("2.0.0", {"colour": "red"})


@pytest.mark.parametrize("isolated_first", [True, False])
async def test_moving_in_or_out_waits_for_a_restart(hass, add_on, isolated_first: bool) -> None:
    add_on.install("1.0.0", isolated=isolated_first)
    assert await async_setup_component(hass, "psm_reloader", {})
    entry = await add_entry(hass)
    add_on.install("2.0.0", isolated=not isolated_first)
    with pytest.raises(helper().ReloadError, match="moves with the next restart"):
        await helper().async_reload_integration(hass, "tryout")
    assert entry.state is ConfigEntryState.LOADED, "and goes on until then"
    assert (await about(hass))["version"] == "1.0.0"


async def test_what_it_may_do_is_up_to_the_user_and_can_change(hass, add_on) -> None:
    asks = {"module": "homeassistant.components.hassio", "action": "shell_command", "data": "cloud"}
    hass.data["cloud"] = "a token"
    add_on.install("1.0.0")
    await add_entry(hass)
    found = await about(hass, **asks)
    assert "no permission for the module homeassistant.components.hassio" in found["module"]
    assert "no permission for actions of shell_command" in found["action"]
    assert "no permission for what is kept as cloud" in found["data"]
    assert (await about(hass, action="light"))["action"] == "ServiceNotFound", "others are asked"

    add_on.install("1.0.0", access={"permissions": ["supervisor", "commands", "accounts"]})
    await helper().async_reload_integration(hass, "tryout")
    found = await about(hass, **asks)
    assert (found["module"], found["action"]) == ("HassioNotReadyError", "ServiceNotFound")
    assert found["data"] == "a token"


async def test_one_that_is_removed_is_ended(hass, add_on) -> None:
    add_on.install("1.0.0")
    await add_entry(hass)
    manager = hass.data["psm_reloader"]["manager"]
    pid = (await manager.async_about())["tryout"]["pid"]
    await manager.async_drop("tryout")
    await until(lambda: not Path(f"/proc/{pid}").exists())
    assert await manager.async_about() == {}


async def test_without_what_it_needs_the_helper_does_the_rest(hass, monkeypatch, caplog) -> None:
    """Home Assistant could not install msgpack, say."""
    monkeypatch.setitem(sys.modules, "msgpack", None)
    for name in [n for n in sys.modules if n.startswith("isolation")]:
        monkeypatch.delitem(sys.modules, name)
    with caplog.at_level(logging.ERROR):
        assert await async_setup_component(hass, "psm_reloader", {})
    assert "cannot run in processes of their own" in caplog.text
    assert hass.data["psm_reloader"]["manager"] is None
    assert await helper()._renew_isolated(hass, "tryout") is None
    await asyncio.sleep(0)
