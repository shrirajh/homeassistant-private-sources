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

from conftest import HELPER, OPEN, opened, until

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
        if call.data.get("local"):
            found["local"] = __import__("time").strftime("%z")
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
    await hass.config_entries.async_forward_entry_setups(entry, ["sensor", "scene"])
    return True

async def async_unload_entry(hass, entry):
    return await hass.config_entries.async_unload_platforms(entry, ["sensor", "scene"])
"""

SENSOR = """
from homeassistant.components.sensor import SensorEntity

class Version(SensorEntity):
    _attr_name, _attr_unique_id, _attr_native_value = "Tryout version", "version", "{version}"

class Named(SensorEntity):
    \"\"\"Whose name and unit come from translations, for which it has to know its platform.\"\"\"
    _attr_has_entity_name, _attr_translation_key, _attr_unique_id = True, "named", "named"

    async def async_added_to_hass(self):
        assert "unit_of_measurement" in self._unit_of_measurement_translation_key
        self._attr_native_value = f"{{self!r}} of {{self.platform_data.platform_name}}"

async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([Version(), Named()])
"""

SCENE = """
from homeassistant.components.scene import BaseScene
from homeassistant.util import dt

class Evening(BaseScene):
    \"\"\"Home Assistant's own class counts, and leaves to this one what is to happen.\"\"\"
    _attr_name, _attr_unique_id = "Tryout evening", "evening"

    async def _async_activate(self, **kwargs):
        self._async_record_activation()
        self.async_write_ha_state()
        zone = str(dt.get_default_time_zone())
        self.hass.bus.async_fire("tryout_evening", {"zone": zone, "with": kwargs})

async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([Evening()])
"""


class AddOn:
    """What it does with files, without the repositories."""

    def __init__(self, config: Path) -> None:
        self.targets = Targets(config, config / "addons")
        self.config = config

    def install(
        self, version: str, *, isolated: bool = True, access: dict | None = None,
        machine: str | None = None, requirements: list[str] | None = None, open_: bool = True,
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
        (source / "scene.py").write_text(SCENE)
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
            # Whoever is not root cannot close the network, and then nothing starts.
            may = opened(access) if open_ else {"network": OPEN["network"], **(access or {})}
            if os.geteuid() != 0:  # nor can anything else be held, and nothing starts then either
                may["permissions"] = [*may.get("permissions", ()), "unheld"]
            write_settings(self.targets, "tryout", may, machine)
        else:
            shutil.rmtree(self.config / "psm_isolated" / "tryout", ignore_errors=True)


@pytest.fixture
def add_on(tmp_path: Path) -> AddOn:
    return AddOn(tmp_path)


@pytest.fixture
async def hass(tmp_path: Path, compared_before: list[Path]):
    shutil.copytree(
        HELPER,
        tmp_path / "custom_components" / "psm_reloader",
        ignore=shutil.ignore_patterns("__pycache__"),
    )
    (tmp_path / "psm_isolated").mkdir()
    for path in compared_before:
        shutil.copy(path, tmp_path / "psm_isolated")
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
    return sys.modules["custom_components.psm_reloader.reload"]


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


async def test_one_from_the_configuration_file_goes_on_with_that(hass, add_on, tmp_path) -> None:
    from homeassistant.util.yaml import load_yaml

    (tmp_path / "some.yaml").write_text(
        "tryout: {colour: red, sizes: [1, {deep: x}], more: {a: b}}"
    )
    config = load_yaml(str(tmp_path / "some.yaml"))
    assert type(config["tryout"]) is not dict, "but of a kind that knows where it was written"
    add_on.install("1.0.0")
    assert await async_setup_component(hass, "tryout", config)
    add_on.install("2.0.0")
    await helper().async_reload_integration(hass, "tryout")
    found = await about(hass)
    assert found["version"] == "2.0.0"
    assert found["yaml"] == {"colour": "red", "sizes": [1, {"deep": "x"}], "more": {"a": "b"}}


async def test_it_knows_the_time_of_the_house_and_what_is_asked_of_its_entities(
    hass, add_on
) -> None:
    """What Home Assistant's own classes ask of it by a name with an underscore, too."""
    await hass.config.async_update(time_zone="Pacific/Auckland")
    heard = []
    hass.bus.async_listen("tryout_evening", lambda e: heard.append(e.data))
    add_on.install("1.0.0")
    await add_entry(hass)
    [named] = [s for s in hass.states.async_all("sensor") if s.state != "1.0.0"]
    assert named.state == "<entity unknown.unknown=unknown> of tryout", "as it is still being added"

    async def activate() -> dict:
        heard.clear()
        what = {"entity_id": "scene.tryout_evening", "transition": 2}
        await hass.services.async_call("scene", "turn_on", what, blocking=True)
        await until(lambda: heard)
        return heard[0]

    assert await activate() == {"zone": "Pacific/Auckland", "with": {"transition": 2.0}}
    assert hass.states.get("scene.tryout_evening").state != "unknown", "Home Assistant's part"
    await hass.config.async_update(time_zone="Europe/Paris")
    async with asyncio.timeout(5):
        while (await activate())["zone"] != "Europe/Paris":
            await asyncio.sleep(0.05)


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
    assert "no permission for get_info of hassio" in found["module"]
    assert "no permission for the action shell_command." in found["action"]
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


async def test_new_files_of_the_helper_wait_for_home_assistant(hass, add_on, caplog) -> None:
    """They are replaced while it is running. What is running stays, and says why nothing starts."""
    ours = Path(add_on.config, "custom_components/psm_reloader/isolation/guest.py")
    add_on.install("1.0.0")
    assert await async_setup_component(hass, "psm_reloader", {})
    before = ours.read_bytes()
    ours.write_bytes(before + b"\n# another version\n")
    entry = await add_entry(hass)
    assert entry.state is not ConfigEntryState.LOADED
    assert "Restart Home Assistant, so that it loads them too" in caplog.text
    ours.write_bytes(before)
    await helper().async_reload_integration(hass, "tryout")
    assert entry.state is ConfigEntryState.LOADED
    ours.write_bytes(before + b"\n# another version\n")
    await helper().async_reload_integration(hass, "tryout")
    assert (await about(hass))["version"] == "1.0.0", "from what was loaded before"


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
    assert sys.modules["custom_components.psm_reloader.isolation.parts"].missing.keys() == {
        "isolation"
    }
    await asyncio.sleep(0)


GRANTED = """
import asyncio
import os
import sqlite3
from pathlib import Path

from homeassistant.helpers.storage import Store
from homeassistant.util.yaml import load_yaml


async def async_setup_entry(hass, entry):
    config, said = Path(hass.config.config_dir), {}

    async def attempt(name, what):
        try:
            found = what()
            said[name] = await found if asyncio.iscoroutine(found) else found
        except Exception as err:
            said[name] = type(err).__name__

    def add(path):
        with open(path, "a") as file:
            file.write("+")
        return Path(path).read_text()

    await attempt("letter", lambda: (config / "letters/one.txt").read_text())
    await attempt("letter changed", lambda: add(config / "letters/one.txt"))
    await attempt("other letter", lambda: (config / "letters/two.txt").read_text())
    await attempt("key", lambda: (config / ".storage/keys/lamp").read_text())
    await attempt("key changed", lambda: add(config / ".storage/keys/lamp"))
    await attempt("everything stored", lambda: sorted(os.listdir(config / ".storage")))
    await attempt("sign in", lambda: (config / ".storage/auth").read_text())
    await attempt("secrets", lambda: dict(load_yaml(str(config / "secrets.yaml")) or {}))
    await attempt("a link", lambda: (config / "innocent.txt").read_text())
    await attempt("another's store", Store(hass, 1, "energy").async_load)
    await attempt("another's other store", Store(hass, 1, "person").async_load)
    await attempt("its file", lambda: add(config / "tryout.db"))
    await attempt("a list", lambda: sorted(p.name for p in config.iterdir()))
    await attempt("orders", lambda: add(config / "configuration.yaml"))
    await attempt("orders gone", lambda: os.remove(config / "scripts.yaml"))
    await attempt("moved away", lambda: os.rename(config / "tryout.db", "/usr/lib/moved.db"))
    await attempt("a device", lambda: os.close(os.open("/dev/ttyUSBnone", os.O_RDWR)))
    await attempt("history", lambda: sqlite3.connect(config / "home-assistant_v2.db").close())
    await attempt("own code", lambda: sorted(os.listdir(Path(__file__).parent))[0])
    hass.states.async_set("tryout.said", "x", said)
    return True


async def async_unload_entry(hass, entry):
    return True
"""


@pytest.mark.skipif(os.geteuid() != 0, reason="only root can give a process its own view of files")
async def test_it_may_have_some_of_what_is_kept_from_it(hass, add_on, tmp_path) -> None:
    (tmp_path / "letters").mkdir()
    (tmp_path / ".storage/keys").mkdir(parents=True)
    for name, text in {
        "letters/one.txt": "one", "letters/two.txt": "two", ".storage/keys/lamp": "lamp",
        ".storage/auth": "sign in", "secrets.yaml": "wifi: hunter2\ngate: 1234\n",
        ".storage/energy": json.dumps({"version": 1, "key": "energy", "data": {"a": 1}}),
        ".storage/person": json.dumps({"version": 1, "key": "person", "data": {}}),
        "configuration.yaml": "a: 1\nscript: !include scripts.yaml\n", "scripts.yaml": "", "tryout.db": "data", "home-assistant_v2.db": "history",
    }.items():  # fmt: skip
        (tmp_path / name).write_text(text)
    (tmp_path / "innocent.txt").symlink_to(".storage/auth")

    async def said(access: dict) -> dict:
        add_on.install("1.0.0", access=access)
        code = tmp_path / "psm_isolated/tryout/custom_components/tryout/__init__.py"
        code.write_text(GRANTED)
        if hass.config_entries.async_entries("tryout"):
            await helper().async_reload_integration(hass, "tryout")
        else:
            entry = await add_entry(hass)
            assert entry.state is ConfigEntryState.LOADED, entry.reason
        return dict(hass.states.get("tryout.said").attributes)

    async def refused() -> dict:
        about = (await hass.data["psm_reloader"]["manager"].async_about())["tryout"]
        return {one["what"]: one["allowed_by"] for one in about["refused"]}

    # A folder of its own: its files have moved there, and nobody else's are to be seen. What it
    # looked for is written down with what would allow it.
    got = await said({})
    assert got["its file"] == "data+" and not (tmp_path / "tryout.db").exists()
    assert got["a list"] == ["custom_components", "psm_isolated", "tryout.db"] and got["own code"]
    for name in (
        "letter",
        "key",
        "sign in",
        "secrets",
        "a link",
        "everything stored",
        "another's store",
    ):
        assert got[name] in ("FileNotFoundError", "PermissionError"), (name, got[name])
    wanted = {
        "letters/one.txt", "writing to letters/one.txt", ".storage/keys/lamp", ".storage",
        "secrets.yaml", "writing to configuration.yaml", "what energy has stored as energy",
        "writing to /usr/lib/moved.db",
    }  # fmt: skip
    await until(lambda: wanted <= _refusals(hass))
    by = await refused()
    assert by["letters/one.txt"] == {"file": "letters/one.txt"}
    assert by["writing to letters/one.txt"] == {"file": "letters/one.txt", "write": True}
    assert by[".storage/keys/lamp"] == {"file": ".storage/keys/lamp"}
    assert by[".storage"] == {"permission": "secrets"}
    assert by["secrets.yaml"] == {"secret": "*"}
    assert by["writing to configuration.yaml"] == {"file": "configuration.yaml", "write": True}
    assert by["what energy has stored as energy"] == {"storage": "energy"}
    assert by["writing to /usr/lib/moved.db"] == {}, "that is no file of the user's"
    assert "/dev/ttyUSBnone" not in by, "there is none"
    assert not any("tryout" in what for what in by)
    assert (tmp_path / "configuration.yaml").read_text().endswith("scripts.yaml\n")

    # Some of it, and nothing that is next to it.
    some = {"files": [{"path": ".storage/keys"}, {"path": "innocent.txt"},
                      {"path": "letters/one.txt", "write": True},
                      {"path": "configuration.yaml", "write": True}],
            "secrets": ["gate", "no_such"], "storage": ["energy"]}  # fmt: skip
    got = await said({"shares": some})
    assert (got["key"], got["key changed"]) == ("lamp", "OSError")
    assert got["everything stored"] == ["keys"] and got["sign in"] == "FileNotFoundError"
    assert got["secrets"] == {"gate": 1234}
    assert got["another's store"] == {"a": 1} and got["another's other store"] == "PermissionError"
    assert got["orders"].startswith("a: 1") and "sign in" not in got["a link"]
    assert (tmp_path / ".storage/keys/lamp").read_text() == "lamp"
    assert (tmp_path / "configuration.yaml").read_text().endswith("scripts.yaml\n+")
    assert got["letter changed"] == "one+" and got["other letter"] == "FileNotFoundError"
    # What it opened to look at the history, by the way, is an empty one that it has made itself.
    assert set(got["a list"]) == {
        ".storage", "configuration.yaml", "custom_components", "home-assistant_v2.db",
        "innocent.txt", "letters", "psm_isolated", "secrets.yaml", "tryout.db"}  # fmt: skip

    # Nothing is left of that when it is taken away, not even an empty place.
    got = await said({})
    # The one with the orders is what it has made itself, when it had none to add to.
    assert set(got["a list"]) == {"configuration.yaml", "custom_components", "psm_isolated",
                                  "home-assistant_v2.db", "tryout.db"}  # fmt: skip
    assert set(got["orders"]) == {"+"}
    assert got["secrets"] == "FileNotFoundError" and got["its file"] == "data+++"

    # And with the folder that everybody shares, its files are back in there.
    got = await said({"permissions": ["configuration"]})
    assert got["its file"] == "data++++" == (tmp_path / "tryout.db").read_text()
    assert got["letter changed"] == "one++" and got["orders"].endswith("++")
    assert got["secrets"] == {} and got["everything stored"] == []
    assert got["key"] == got["a link"] == "FileNotFoundError"


def _refusals(hass) -> set[str]:
    [extension] = hass.data["psm_reloader"]["manager"].extensions.values()
    return {one["what"] for one in extension.refusals.all()}
