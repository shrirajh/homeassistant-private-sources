"""The Private Source Manager helper against a real Home Assistant core: a custom integration is
updated on disk and reloaded without a restart.

Needs Home Assistant installed, so it runs inside the official image (see DEVELOPMENT.md and CI);
skipped elsewhere.
"""

from __future__ import annotations

import shutil
import sys
import threading
from pathlib import Path

import pytest

pytest.importorskip("homeassistant")

from homeassistant import loader  # noqa: E402
from homeassistant.config_entries import ConfigEntries, ConfigEntry, ConfigEntryState  # noqa: E402
from homeassistant.core import HomeAssistant  # noqa: E402
from homeassistant.helpers import frame  # noqa: E402

pytestmark = pytest.mark.asyncio

COMPANION = (
    Path(__file__).resolve().parents[1] / "private_source_manager/app/psm/companion/psm_reloader"
)

INIT = """
VERSION = "{version}"

async def async_setup(hass, config):
    hass.data["demo_setups"] = hass.data.get("demo_setups", 0) + 1
    return True

async def async_setup_entry(hass, entry):
    if VERSION.endswith("broken"):
        raise RuntimeError("it is broken")
    hass.data["demo"] = VERSION
    hass.config.components.add("demo.sensor")  # as Home Assistant does for each platform
    return True

async def async_unload_entry(hass, entry):
    if {unload}:
        hass.data.pop("demo", None)
    return {unload}
"""


def write_demo(config: Path, version: str, *, unload: bool = True) -> None:
    root = config / "custom_components" / "demo"
    root.mkdir(parents=True, exist_ok=True)
    (root / "manifest.json").write_text(
        f'{{"domain": "demo", "name": "Demo", "version": "{version}", "config_flow": true, '
        '"codeowners": [], "documentation": "https://example.invalid", "iot_class": "local_push"}',
        encoding="utf-8",
    )
    (root / "__init__.py").write_text(INIT.format(version=version, unload=unload), encoding="utf-8")
    (root / "config_flow.py").write_text(
        "from homeassistant.config_entries import ConfigFlow\n\n\n"
        "class DemoFlow(ConfigFlow, domain='demo'):\n    VERSION = 1\n",
        encoding="utf-8",
    )


@pytest.fixture
async def hass(tmp_path: Path):
    shutil.copytree(COMPANION, tmp_path / "custom_components" / "psm_reloader")
    hass = HomeAssistant(str(tmp_path))
    hass.config.skip_pip = True
    frame.async_setup(hass)
    loader.async_setup(hass)
    hass.config_entries = ConfigEntries(hass, {})
    await hass.config_entries.async_initialize()
    await hass.async_start()
    yield hass
    await hass.async_stop(force=True)
    for name in [n for n in sys.modules if n.startswith("custom_components")]:
        del sys.modules[name]


async def add_entry(hass: HomeAssistant) -> ConfigEntry:
    entry = ConfigEntry(
        version=1,
        minor_version=1,
        domain="demo",
        title="Demo",
        source="user",
        unique_id=None,
        data={},
        options={},
        discovery_keys={},
        subentries_data=None,
    )
    await hass.config_entries.async_add(entry)
    await hass.async_block_till_done()
    return entry


async def reloader(hass: HomeAssistant):
    integration = await loader.async_get_integration(hass, "psm_reloader")
    return await integration.async_get_component()


async def test_updated_code_runs_after_reload(hass: HomeAssistant, tmp_path: Path) -> None:
    write_demo(tmp_path, "1.0.0")
    entry = await add_entry(hass)
    assert hass.data["demo"] == "1.0.0" and entry.state is ConfigEntryState.LOADED

    write_demo(tmp_path, "2.0.0")  # what the add-on does on an update
    result = await (await reloader(hass)).reload.async_reload_integration(hass, "demo")

    assert result == {"domain": "demo", "version": "2.0.0", "entries": 1}
    assert hass.data["demo"] == "2.0.0" and entry.state is ConfigEntryState.LOADED
    assert (
        hass.data["demo_setups"] == 2
    )  # the integration's own async_setup ran again, with the new code
    assert (await loader.async_get_integration(hass, "demo")).version == "2.0.0"


async def test_an_update_that_does_not_start_is_told_and_the_next_one_does(
    hass: HomeAssistant, tmp_path: Path
) -> None:
    write_demo(tmp_path, "1.0.0")
    entry = await add_entry(hass)
    module = (await reloader(hass)).reload
    write_demo(tmp_path, "2.0.0-broken")
    with pytest.raises(module.ReloadError, match="Demo failed to set up"):
        await module.async_reload_integration(hass, "demo")
    assert "demo.sensor" not in hass.config.components, "or it would be imported on the loop"
    write_demo(tmp_path, "3.0.0")
    assert (await module.async_reload_integration(hass, "demo"))["entries"] == 1
    assert hass.data["demo"] == "3.0.0" and entry.state is ConfigEntryState.LOADED


async def test_refusing_to_unload_leaves_it_running(hass: HomeAssistant, tmp_path: Path) -> None:
    write_demo(tmp_path, "1.0.0", unload=False)
    entry = await add_entry(hass)
    module = (await reloader(hass)).reload
    write_demo(tmp_path, "2.0.0")
    with pytest.raises(module.ReloadError, match="refused to unload"):
        await module.async_reload_integration(hass, "demo")
    # Home Assistant marks it FAILED_UNLOAD; the old code keeps running and nothing was forgotten.
    assert entry.state is ConfigEntryState.FAILED_UNLOAD and hass.data["demo"] == "1.0.0"
    assert "custom_components.demo" in sys.modules


async def test_refuses_itself_built_ins_and_unknown(hass: HomeAssistant) -> None:
    module = (await reloader(hass)).reload
    for domain, reason in (
        ("psm_reloader", "can't be reloaded"),
        ("../x", "can't be reloaded"),
        ("sun", "part of Home Assistant"),
        ("nope", "isn't installed"),
    ):
        with pytest.raises(module.ReloadError, match=reason):
            await module.async_reload_integration(hass, domain)


async def add_helper(hass: HomeAssistant) -> ConfigEntry:
    # Its own dependencies need a web server and users, which is more than there is here.
    hass.config.components.add("websocket_api")
    entry = ConfigEntry(
        version=1,
        minor_version=1,
        domain="psm_reloader",
        title="Private Source Manager helper",
        source="user",
        unique_id=None,
        data={},
        options={},
        discovery_keys={},
        subentries_data=None,
    )
    await hass.config_entries.async_add(entry)
    await hass.async_block_till_done()
    return entry


def watching() -> list[threading.Thread]:
    return [t for t in threading.enumerate() if t.name == "psm-freeze-watch"]


async def test_watches_for_freezes_while_it_is_set_up(hass: HomeAssistant, tmp_path: Path) -> None:
    """And tells about one that Home Assistant did not get over."""
    folder = tmp_path / "psm_freezes"
    folder.mkdir()
    report = folder / "freeze-20261226-132631.txt"
    report.write_text(
        "Home Assistant stopped responding.\nBusy in: custom integration demo\n\n--- stack ---\n",
        encoding="utf-8",
    )
    entry = await add_helper(hass)
    assert entry.state is ConfigEntryState.LOADED
    assert len(watching()) == 1

    [told] = hass.data["persistent_notification"].values()
    assert "Busy in: custom integration demo" in told["message"]
    assert report.name in told["message"] and "stack" not in told["message"]

    [thread] = watching()
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_add_executor_job(thread.join, 30)
    assert watching() == []


async def test_stops_watching_when_home_assistant_stops(hass: HomeAssistant) -> None:
    await add_helper(hass)
    [thread] = watching()
    hass.bus.async_fire("homeassistant_stop")
    await hass.async_block_till_done()
    await hass.async_add_executor_job(thread.join, 30)
    assert watching() == []
